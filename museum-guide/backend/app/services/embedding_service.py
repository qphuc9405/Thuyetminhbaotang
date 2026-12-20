"""Inference ONNX cục bộ và chỉ mục vector numpy trỏ về các chunk SQLite."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from threading import Timer
from typing import Sequence

import numpy as np

from ..config import Settings

COLLECTION = "museum-chunks-v1"
META_FILE = "meta.json"
VECTORS_FILE = "vectors.npy"


def fingerprint(value) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


class OnnxTextModel:
    def __init__(self, root: Path, filename: str, threads: int, max_length: int):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.path = root / "onnx" / filename
        self.tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=max_length)
        self.tokenizer.enable_padding(pad_id=self.tokenizer.token_to_id("<pad>") or 0, pad_token="<pad>")
        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        self.session = ort.InferenceSession(str(self.path), sess_options=options, providers=["CPUExecutionProvider"])
        self.inputs = {item.name for item in self.session.get_inputs()}

    def run(self, texts: Sequence, options=None) -> tuple[np.ndarray, np.ndarray]:
        tokens = self.tokenizer.encode_batch(list(texts))
        mask = np.array([t.attention_mask for t in tokens], dtype=np.int64)
        data = {"input_ids": np.array([t.ids for t in tokens], dtype=np.int64), "attention_mask": mask,
                "token_type_ids": np.array([t.type_ids for t in tokens], dtype=np.int64)}
        return self.session.run(None, {key: data[key] for key in self.inputs}, run_options=options)[0], mask


class E5Embedder(OnnxTextModel):
    def __init__(self, settings: Settings):
        super().__init__(settings.embedding_path, "model.onnx", settings.ai_cpu_threads, 512)
        self.name = settings.embedding_model
        from tokenizers import Tokenizer
        self.counter = Tokenizer.from_file(str(settings.embedding_path / "tokenizer.json"))
        self.counter.no_truncation()
        self.counter.no_padding()

    def passage_texts(self, chunks: Sequence[dict], strategy: str) -> list[str]:
        """Keep the full evidence body; spend only the remaining token budget on headings.

        Existing historical records already respect page/source boundaries. Never
        silently truncate the sentence containing the date, person or measurement.
        """
        if strategy == "body":
            return [c["content"] for c in chunks]
        from tokenizers import Tokenizer
        counter = Tokenizer.from_file(str(self.path.parents[1] / "tokenizer.json"))
        result = []
        for chunk in chunks:
            body = chunk["content"]
            if len(counter.encode("passage: " + body).ids) > 512:
                raise ValueError(f"Đoạn {chunk['chunk_id']} vượt 512 token; cần chia theo câu trước khi nhúng.")
            heading = " | ".join(dict.fromkeys(str(chunk[key])[:150] for key in
                                ("source_title", "chapter", "section", "zone_id") if chunk.get(key)))
            while heading and len(counter.encode(f"passage: {heading}\n{body}").ids) > 512:
                heading = heading[:-12]
            result.append(f"{heading}\n{body}" if heading else body)
        return result

    def encode(self, texts: Sequence[str], prefix: str) -> np.ndarray:
        if prefix == "passage" and any(len(self.counter.encode(f"passage: {t}").ids) > 512 for t in texts):
            raise ValueError("Một đoạn vượt 512 token E5; cần chia theo câu trước khi nhúng, không cắt ngầm bằng tokenizer.")
        last_hidden, mask = self.run([f"{prefix}: {t}" for t in texts])
        pooled = (last_hidden * mask[..., None]).sum(axis=1) / mask.sum(axis=1, keepdims=True)
        return np.float32(pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12))


class BgeReranker(OnnxTextModel):
    def __init__(self, settings: Settings):
        super().__init__(settings.rerank_path, "model_quantized.onnx", settings.ai_cpu_threads, 512)
        self.name = settings.rerank_model
        self.timeout = settings.rag_rerank_timeout_s

    def scores(self, query: str, passages: Sequence[str]) -> list[float]:
        import onnxruntime as ort

        options = ort.RunOptions()
        timer = Timer(self.timeout, setattr, args=(options, "terminate", True))
        timer.start()
        scores = []
        try:
            for start in range(0, len(passages), 4):
                logits, _ = self.run([(query, text) for text in passages[start:start + 4]], options)
                scores.extend(logits.reshape(-1).tolist())
        finally:
            timer.cancel()
        if len(scores) != len(passages) or not np.isfinite(scores).all():
            raise ValueError("Điểm reranker không hợp lệ.")
        return scores


def model_revision(settings: Settings) -> str:
    digest = hashlib.sha256()
    digest.update(settings.embedding_model.encode())
    if settings.embedding_strategy != "body":
        digest.update(b"historical-passages-v1:source-heading:full-body:512")
    for name in ("onnx/model.onnx", "tokenizer.json"):
        with (settings.embedding_path / name).open("rb") as source:
            for block in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(block)
    return digest.hexdigest()


def record_metadata(chunk: dict) -> dict:
    keys = ("source_id", "source_type", "chapter_id", "printed_page", "printed_page_end",
            "pdf_page", "language", "event_date", "verification_status", "area_id", "zone_id", "topic_id", "item_id")
    return {**{key: chunk[key] for key in keys if chunk.get(key) is not None},
            "image_ids": json.dumps(chunk.get("image_ids") or []),
            "revision": fingerprint(chunk), "text_hash": fingerprint(chunk["content"])}


def manifest(chunks: list[dict]) -> str:
    return fingerprint(sorted((c["chunk_id"], fingerprint(c)) for c in chunks))


def _normalize_rows(matrix: np.ndarray) -> np.ndarray:
    arr = np.asarray(matrix, dtype=np.float32)
    if arr.size == 0:
        return arr.reshape(0, 0)
    if arr.ndim == 1:
        arr = arr.reshape(1, -1)
    norms = np.maximum(np.linalg.norm(arr, axis=1, keepdims=True), 1e-12)
    return np.float32(arr / norms)


def vector_index_ready(path: Path) -> bool:
    return (path / META_FILE).is_file() and (path / VECTORS_FILE).is_file()


class VectorCollection:
    """Chỉ mục vector numpy đọc từ `meta.json` + `vectors.npy` (tìm cosine chính xác)."""

    def __init__(self, metadata: dict, ids: list[str], metadatas: list[dict], embeddings: np.ndarray):
        self.metadata = metadata
        self.ids = ids
        self.metadatas = metadatas
        self.embeddings = _normalize_rows(embeddings) if len(ids) else np.empty((0, 0), dtype=np.float32)
        self._pos = {cid: idx for idx, cid in enumerate(ids)}

    def count(self) -> int:
        return len(self.ids)

    def get(self, ids: list[str] | None = None, include: list[str] | None = None) -> dict:
        if ids is None:
            return {"ids": list(self.ids), "metadatas": list(self.metadatas)}
        found_ids, found_metas = [], []
        for cid in ids:
            idx = self._pos.get(cid)
            if idx is not None:
                found_ids.append(cid)
                found_metas.append(self.metadatas[idx])
        return {"ids": found_ids, "metadatas": found_metas}

    def query_scores(self, query_vec: np.ndarray, k: int, ids: list[str] | None) -> dict[str, float]:
        if not self.ids or k <= 0:
            return {}
        q = _normalize_rows(query_vec)[0]
        if ids is not None:
            idxs = [self._pos[cid] for cid in ids if cid in self._pos]
            if not idxs:
                return {}
            sims = self.embeddings[idxs] @ q
            cand_ids = [self.ids[i] for i in idxs]
        else:
            sims = self.embeddings @ q
            cand_ids = self.ids
        top_n = min(k, len(cand_ids))
        order = np.argsort(-sims)[:top_n]
        return {cand_ids[int(i)]: float(sims[int(i)]) for i in order}


def _load_raw_store(path: Path) -> tuple[dict, list[str], list[dict], np.ndarray]:
    meta_path, vec_path = path / META_FILE, path / VECTORS_FILE
    if not (meta_path.is_file() and vec_path.is_file()):
        return {}, [], [], np.empty((0, 0), dtype=np.float32)
    payload = json.loads(meta_path.read_text(encoding="utf-8"))
    ids = list(payload.get("ids") or [])
    metadatas = list(payload.get("metadatas") or [])
    embeddings = np.load(vec_path, allow_pickle=False)
    if len(ids) != len(metadatas) or (len(ids) and embeddings.shape[0] != len(ids)):
        raise ValueError("Chỉ mục vector numpy bị lệch giữa meta.json và vectors.npy.")
    return dict(payload.get("state") or {}), ids, metadatas, embeddings


def _save_raw_store(path: Path, state: dict, ids: list[str], metadatas: list[dict], embeddings: np.ndarray) -> None:
    vec_tmp = path / f"{VECTORS_FILE}.tmp"
    meta_tmp = path / f"{META_FILE}.tmp"
    with vec_tmp.open("wb") as fh:
        np.save(fh, np.asarray(embeddings, dtype=np.float32), allow_pickle=False)
    os.replace(vec_tmp, path / VECTORS_FILE)
    meta_tmp.write_text(
        json.dumps({"collection": COLLECTION, "state": state, "ids": ids, "metadatas": metadatas}, ensure_ascii=False),
        encoding="utf-8",
    )
    os.replace(meta_tmp, path / META_FILE)


def dense_collection(settings: Settings, chunks: list[dict]):
    if not vector_index_ready(settings.vector_db_path):
        raise FileNotFoundError("Chưa có chỉ mục vector. Chạy ./run.sh build-index.")
    state, ids, metadatas, embeddings = _load_raw_store(settings.vector_db_path)
    expected = {"model": settings.embedding_model, "corpus": manifest(chunks), "revision": model_revision(settings), "ready": True}
    if any(state.get(key) != value for key, value in expected.items()) or len(ids) != len(chunks):
        raise ValueError("Chỉ mục vector lệch với SQLite hoặc model. Chạy ./run.sh build-index.")
    return None, VectorCollection(state, ids, metadatas, embeddings)


class DenseIndex:
    def __init__(self, settings: Settings, chunks: list[dict]):
        self.client, self.collection = dense_collection(settings, chunks)
        self.embedder = E5Embedder(settings)
        self.name = self.embedder.name

    def scores(self, query: str, k: int, ids: list[str] | None) -> dict[str, float]:
        q_vec = self.embedder.encode([query], "query")
        return self.collection.query_scores(q_vec, k, ids)


def update_vector_index(settings: Settings, chunks: list[dict]) -> dict:
    """Upsert chunk mới/đổi và xóa ID đã bỏ trong chỉ mục vector numpy. Chỉ chạy khi backend đang dừng."""
    from fcntl import flock, LOCK_EX

    settings.vector_db_path.mkdir(parents=True, exist_ok=True)
    with (settings.vector_db_path / ".build.lock").open("a") as lock:
        flock(lock, LOCK_EX)
        revision = model_revision(settings)
        state = {"model": settings.embedding_model, "revision": revision, "corpus": manifest(chunks), "ready": False}
        try:
            old_state, old_ids, old_metas, old_vecs = _load_raw_store(settings.vector_db_path)
        except Exception:
            old_state, old_ids, old_metas, old_vecs = {}, [], [], np.empty((0, 0), dtype=np.float32)

        model_changed = old_state.get("revision") != revision
        old_pos = {} if model_changed else {cid: idx for idx, cid in enumerate(old_ids)}
        old_metadata = {} if model_changed else {cid: meta or {} for cid, meta in zip(old_ids, old_metas)}

        records = [(c, record_metadata(c)) for c in chunks]
        changed, metadata_only = [], []
        for c, md in records:
            cid = c["chunk_id"]
            previous = old_metadata.get(cid, {})
            if model_changed or cid not in old_pos or any(previous.get(key) != value for key, value in md.items()):
                target = metadata_only if (not model_changed and cid in old_pos and previous.get("text_hash") == md["text_hash"]) else changed
                target.append((c, md))

        removed = sorted(set(old_ids) - {c["chunk_id"] for c in chunks})
        ready_state = {**state, "ready": True}
        if changed or metadata_only or removed or old_state != ready_state or not vector_index_ready(settings.vector_db_path):
            encoded_map: dict[str, np.ndarray] = {}
            if changed:
                embedder = E5Embedder(settings)
                for start in range(0, len(changed), 16):
                    batch = changed[start:start + 16]
                    texts = (embedder.passage_texts([c for c, _ in batch], settings.embedding_strategy)
                             if settings.embedding_strategy != "body" else [c["content"] for c, _ in batch])
                    vecs = _normalize_rows(embedder.encode(texts, "passage"))
                    for (c, _), vec in zip(batch, vecs):
                        encoded_map[c["chunk_id"]] = vec

            new_ids = [c["chunk_id"] for c, _ in records]
            new_metas = [md for _, md in records]
            if new_ids:
                rows = [encoded_map[cid] if cid in encoded_map else old_vecs[old_pos[cid]] for cid in new_ids]
                new_vecs = _normalize_rows(np.vstack(rows))
            else:
                new_vecs = np.empty((0, 0), dtype=np.float32)
            _save_raw_store(settings.vector_db_path, ready_state, new_ids, new_metas, new_vecs)

        return {**ready_state, "records": len(chunks), "upserted": len(changed),
                "metadata_updated": len(metadata_only), "removed": len(removed)}


# Giữ tên cũ để tương thích ngược với các script/test hiện có.
update_chroma = update_vector_index
