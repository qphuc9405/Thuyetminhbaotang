#!/usr/bin/env python3
"""Chạy bộ Cầu Hiền Lương bằng API FastAPI tại chỗ và Ollama loopback thật."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url

from run_retrieval_eval import ROOT, units_covered

sys.path.insert(0, str(ROOT / "backend"))
from app.config import Settings
from app.main import create_app
from app.services import rag_service
from app.services.text_utils import fold

DATASET = ROOT / "tests/evaluation/rag_test_dataset_bridge.json"


def chunk_ref(chunk):
    keys = ("chunk_id", "source_id", "source_title", "zone_id", "area_id", "printed_page", "printed_page_end",
            "pdf_page", "pdf_page_end", "section", "verification_status")
    return {key: chunk[key] for key in keys if chunk.get(key) is not None}


def matches(actual, expected):
    return all(actual.get(key) == value for key, value in expected.items())


def coverage(chunks, expected):
    if not expected:
        return None
    # Dùng đơn vị chunk của bộ retrieval hiện có; mỗi nhóm chứa các đoạn thay thế nhau.
    hits = 0
    for group in expected:
        candidates = [c for c in chunks if any(matches(c, ref) for ref in group)]
        found, _ = units_covered(candidates, {
            "expected_pages": [], "expected_chunk_ids": [ref["chunk_id"] for ref in group],
        })
        hits += bool(found)
    return hits / len(expected)


def match_text(text):
    text = fold(re.sub(r"\[S\d+\]", "", text, flags=re.I))
    text = " ".join(text.split())
    return re.sub(r"(?<=\d)\s*m(?:et)?\b", " m", text)


def automatic_scores(item, payload, trace, ranked, context):
    expected = item["expected_sources"]
    cited = [c for c in payload["sources"] if c["cited"]]
    answer = match_text(payload["answer"])

    def has_term(term):
        term = match_text(term)
        decimal_boundary = r"(?<!\d[.,])" if term[0].isdigit() else ""
        return bool(re.search(decimal_boundary + r"(?<!\w)" + re.escape(term) + r"(?!\w)", answer))

    missing = [group for group in item["grading"]["required_terms"] if not any(has_term(term) for term in group)]
    abstained = payload["insufficient_evidence"]
    if item["grading"]["mode"] == "abstain":
        precision = citation_coverage = None
        citations = float(abstained and not cited)
        behavior = float(abstained and bool(answer))
    else:
        cited_refs = []
        location_keys = ("source_id", "chunk_id", "printed_page", "printed_page_end", "pdf_page", "pdf_page_end")
        for citation in cited:
            chunk = context.get(citation["label"])
            if chunk and all(citation.get(key) == chunk.get(key) for key in location_keys):
                cited_refs.append(chunk)
        precision = sum(any(matches(c, ref) for group in expected for ref in group) for c in cited_refs) / len(cited) if cited else 0.0
        citation_coverage = coverage(cited_refs, expected)
        citations = (precision + citation_coverage) / 2
        behavior = float(not abstained and bool(answer) and not missing)
    return {
        "top5_coverage": coverage(ranked[:5], expected),
        "ranked_coverage": coverage(ranked, expected),
        "retrieval": coverage(list(context.values()), expected),
        "citation_precision": precision,
        "citation_coverage": citation_coverage,
        "citations": citations,
        "behavior": behavior,
        "missing_terms": missing,
        "ollama_answer": bool(trace.get("raw_llm_response")),
    }


def evaluate(client, app, items, output):
    original_build_context = rag_service.build_context
    original_answer = app.state.rag.answer
    context = {}
    trace = {}

    def capture_context(*args, **kwargs):
        result = original_build_context(*args, **kwargs)
        context.update({label: {**chunk_ref(c), "content": c["content"]} for label, c in result.source_map.items()})
        return result

    async def capture_answer(*args, **kwargs):
        result = await original_answer(*args, **kwargs)
        trace.update(result.trace)
        return result

    def ask(question, item, session_id):
        trace.clear()
        context.clear()
        scope = {key: item[key] for key in ("zone_id", "item_id") if key in item}
        start = time.perf_counter()
        response = client.post("/api/chat", json={
            "message": question, "language": item["language"], "session_id": session_id, "context": scope,
        })
        response.raise_for_status()
        return {
            "payload": response.json(), "trace": {k: v for k, v in trace.items() if k != "context"},
            "context": dict(context), "latency_s": round(time.perf_counter() - start, 3),
        }

    with patch.object(rag_service, "build_context", capture_context), patch.object(app.state.rag, "answer", capture_answer):
        for item in items:
            session_id = f"eval-bridge-{uuid4().hex}"
            prior = ask(item["prior_question"], item, session_id) if item.get("prior_question") else None
            row = ask(item["question"], item, session_id)
            row["test_id"] = item["test_id"]
            row["prior"] = prior
            row["ranked"] = [
                {**chunk_ref(app.state.index.chunk(hit["chunk_id"])), **hit} for hit in row["trace"].get("retrieved", [])
            ]
            row["scores"] = automatic_scores(item, row["payload"], row["trace"], row["ranked"], row["context"])
            output.write(json.dumps(row, ensure_ascii=False) + "\n")
            output.flush()
            p = row["payload"]
            print(item["test_id"], p["mode"], p["insufficient_evidence"], f"{row['latency_s']:.1f}s", p["warnings"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Tệp JSONL chứa trace, nguồn và context thực tế")
    parser.add_argument("--only", nargs="+", help="ID các câu cần chạy, giữ thứ tự trong bộ kiểm thử")
    args = parser.parse_args()
    dataset = json.loads(DATASET.read_text(encoding="utf-8"))
    items = dataset["items"]
    if args.only:
        selected = set(args.only)
        unknown = selected - {it["test_id"] for it in items}
        if unknown:
            parser.error(f"ID không hợp lệ: {', '.join(sorted(unknown))}")
        items = [it for it in items if it["test_id"] in selected]
    if not items or any(it["zone_id"] != "bridge" for it in items):
        parser.error("Bộ kiểm thử chỉ chấp nhận zone_id=bridge.")

    settings = Settings()
    if not settings.offline_mode or not settings.offline_ollama_allowed:
        parser.error("Bật offline_mode và cấu hình model Ollama cục bộ.")
    archive_name = make_url(settings.database_url).database
    if not archive_name or not Path(archive_name).is_file():
        parser.error("Cần một SQLite tư liệu đã được lập chỉ mục.")
    archive = Path(archive_name).resolve()
    with archive.open("rb") as source:
        fingerprint = hashlib.file_digest(source, "sha256").hexdigest()
    with TemporaryDirectory(prefix="bridge-rag-eval-") as tmp:
        scratch = Path(tmp)
        vector_path = settings.vector_db_path
        if settings.rag_retrieval_mode != "sparse":
            if not vector_path.is_dir():
                parser.error("Cần một chỉ mục Chroma đã được chuẩn bị.")
            vector_path = scratch / "chroma"
            copytree(settings.vector_db_path, vector_path)
        settings = settings.model_copy(update={
            "runtime_db_path": scratch / "state.db",
            "database_url": f"sqlite:///{archive.as_uri()}?mode=ro&uri=true",
            "vector_db_path": vector_path,
        })
        app = create_app(settings)
        with TestClient(app) as client:
            health = client.get("/api/health").raise_for_status().json()
            if not health["llm"]["configured"]:
                parser.error("Backend không xác nhận cấu hình Ollama.")
            if settings.rag_retrieval_mode != "sparse" and not health["retrieval"]["dense_ready"]:
                parser.error("Chỉ mục dense chưa sẵn sàng.")
            if settings.rag_rerank_enabled and not health["retrieval"]["reranker_ready"]:
                parser.error("Reranker được cấu hình nhưng chưa sẵn sàng.")
            for item in items:
                scope = (item["zone_id"], None, item.get("item_id"))
                if not app.state.visits.has_scope(*scope):
                    parser.error(f"Ngữ cảnh không tồn tại: {item['test_id']} {scope}")
                for group in item["expected_sources"]:
                    for ref in group:
                        if ref["chunk_id"] not in app.state.index.by_id or not matches(app.state.index.chunk(ref["chunk_id"]), ref):
                            parser.error(f"Nhãn nguồn không khớp corpus: {item['test_id']} {ref['chunk_id']}")
            metadata = {
                "archive": str(archive.relative_to(ROOT)) if archive.is_relative_to(ROOT) else str(archive),
                "archive_sha256": fingerprint,
                "dataset_sha256": hashlib.sha256(DATASET.read_bytes()).hexdigest(),
                "health": health,
            }
            with args.out.open("x", encoding="utf-8") as output:
                output.write(json.dumps({"metadata": metadata}, ensure_ascii=False) + "\n")
                output.flush()
                evaluate(client, app, items, output)


if __name__ == "__main__":
    main()
