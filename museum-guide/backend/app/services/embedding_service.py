"""Inference ONNX cục bộ và chỉ mục Chroma trỏ về các chunk SQLite."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from threading import Timer
from typing import Sequence

import numpy as np

from ..config import Settings

COLLECTION = "museum-chunks-v1"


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


def chroma_client(path: Path):
    import chromadb
    from chromadb.config import Settings as ChromaSettings

    return chromadb.PersistentClient(path=str(path), settings=ChromaSettings(anonymized_telemetry=False))


def dense_collection(settings: Settings, chunks: list[dict]):
    if not (settings.vector_db_path / "chroma.sqlite3").is_file():
        raise FileNotFoundError("Chưa có Chroma. Chạy ./run.sh build-index.")
    client = chroma_client(settings.vector_db_path)
    collection = client.get_collection(COLLECTION, embedding_function=None)
    state = collection.metadata or {}
    expected = {"model": settings.embedding_model, "corpus": manifest(chunks), "revision": model_revision(settings), "ready": True}
    if any(state.get(key) != value for key, value in expected.items()) or collection.count() != len(chunks):
        raise ValueError("Chroma lệch với SQLite hoặc model. Chạy ./run.sh build-index.")
    return client, collection


class DenseIndex:
    def __init__(self, settings: Settings, chunks: list[dict]):
        self.client, self.collection = dense_collection(settings, chunks)
        self.embedder = E5Embedder(settings)
        self.name = self.embedder.name

    def scores(self, query: str, k: int, ids: list[str] | None) -> dict[str, float]:
        result = self.collection.query(query_embeddings=self.embedder.encode([query], "query"), ids=ids,
                                       n_results=min(k, len(ids)) if ids is not None else k, include=["distances"])
        return {cid: 1.0 - d for cid, d in zip(result["ids"][0], result["distances"][0])}


def update_chroma(settings: Settings, chunks: list[dict]) -> dict:
    """Upsert chunk mới/đổi và xóa ID đã bỏ. Chỉ chạy khi backend đang dừng."""
    from fcntl import flock, LOCK_EX

    settings.vector_db_path.mkdir(parents=True, exist_ok=True)
    with (settings.vector_db_path / ".build.lock").open("a") as lock:
        flock(lock, LOCK_EX)
        revision = model_revision(settings)
        state = {"model": settings.embedding_model, "revision": revision, "corpus": manifest(chunks), "ready": False}
        client = chroma_client(settings.vector_db_path)
        collection = client.get_or_create_collection(COLLECTION, embedding_function=None,
                                                     configuration={"hnsw": {"space": "cosine"}})
        if collection.count() and (collection.metadata or {}).get("revision") not in {revision, "building"}:
            client.delete_collection(COLLECTION)
            collection = client.create_collection(COLLECTION, embedding_function=None,
                                                  configuration={"hnsw": {"space": "cosine"}})
        old = collection.get(include=["metadatas"])
        old_metadata = {cid: meta or {} for cid, meta in zip(old["ids"], old["metadatas"])}
        model_changed = (collection.metadata or {}).get("revision") != revision
        records = [(c, record_metadata(c)) for c in chunks]
        changed, metadata_only = [], []
        for c, md in records:
            previous = old_metadata.get(c["chunk_id"], {})
            if model_changed or any(previous.get(key) != value for key, value in md.items()):
                target = metadata_only if not model_changed and previous.get("text_hash") == md["text_hash"] else changed
                target.append((c, md))
        removed = sorted(old_metadata.keys() - {c["chunk_id"] for c in chunks})
        if changed or metadata_only or removed or collection.metadata != {**state, "ready": True}:
            collection.modify(metadata=state)
            if changed:
                embedder = E5Embedder(settings)
                for start in range(0, len(changed), 16):
                    batch = changed[start:start + 16]
                    collection.upsert(ids=[c["chunk_id"] for c, _ in batch],
                                      embeddings=embedder.encode(
                                          embedder.passage_texts([c for c, _ in batch], settings.embedding_strategy)
                                          if settings.embedding_strategy != "body" else [c["content"] for c, _ in batch], "passage"),
                                      metadatas=[md for _, md in batch])
            for start in range(0, len(metadata_only), 512):
                batch = metadata_only[start:start + 512]
                collection.update(ids=[c["chunk_id"] for c, _ in batch], metadatas=[md for _, md in batch])
            for start in range(0, len(removed), 512):
                collection.delete(ids=removed[start:start + 512])
            collection.modify(metadata={**state, "ready": True})
        return {**state, "ready": True, "records": collection.count(), "upserted": len(changed),
                "metadata_updated": len(metadata_only), "removed": len(removed)}
