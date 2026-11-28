"""Send the five-zone acceptance cases through FastAPI and the configured Ollama."""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import uuid
from statistics import mean, median
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]


def score_answer(row, fold):
    if not row["sections"]:
        return row["insufficient"]

    def normalized(text):
        text = re.sub(r"(?<=[a-z])[-–—](?=[a-z])", " ", fold(text))
        return re.sub(r"(?<!\d)(\d+)[.,](\d{1,2})(?!\d)",
                      lambda m: ".".join(v for v in (m[1], m[2].rstrip("0")) if v), text)

    text = normalized(row["answer"])
    expected = all(any(re.search(r"(?<!\w)" + re.escape(normalized(value)) + r"(?!\w)", text)
                       for value in alternatives) for alternatives in row["expect"])
    return (expected and not row["insufficient"] and row["mode"] != "extractive_fallback"
            and not any(normalized(value) in text for value in row.get("forbid", [])))


def summarize(rows):
    positives = [row for row in rows if row["sections"]]
    negatives = [row for row in rows if not row["sections"]]
    return {
        "questions": len(rows),
        "answerable": len(positives),
        "recall_at_5": mean(row["recall_at_5"] for row in positives) if positives else None,
        "hit_at_5": mean(bool(row["rank"] and row["rank"] <= 5) for row in positives) if positives else None,
        "mrr": mean(1 / row["rank"] if row["rank"] else 0 for row in positives) if positives else None,
        "citation": sum(row["citation_pass"] for row in positives),
        "reference": sum(row.get("reference_pass", False) for row in positives),
        "answer": sum(row["answer_pass"] for row in rows),
        "zone": sum(row["zone_pass"] for row in rows),
        "passed": sum(row["pass"] for row in rows),
        "abstention": sum(row["answer_pass"] for row in negatives),
        "abstention_total": len(negatives),
        "median_http_ms": median(row["http_ms"] for row in rows) if rows else None,
    }


def read_results(path):
    if not path.exists():
        return {}
    return {row["id"]: row for line in path.read_text(encoding="utf-8").splitlines() if (row := json.loads(line))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--vector", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--backend", type=Path, default=ROOT / "backend")
    parser.add_argument("--zone", action="append")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--case", action="append", help="ID cần chạy lại, ví dụ bridge-02.")
    args = parser.parse_args()
    sys.path.insert(0, str(args.backend.resolve()))
    from app.config import Settings
    from app.main import create_app
    from app.services.text_utils import fold

    cases = json.loads((ROOT / "tests/evaluation/five_zones_cases.json").read_text())
    args.output.mkdir(parents=True, exist_ok=True)
    settings = Settings(database_url=f"sqlite:///{args.db.resolve()}", vector_db_path=args.vector.resolve(),
                        runtime_db_path=args.output / "sessions.db", offline_mode=True, chat_cache_ttl_s=0,
                        images_root=str(ROOT), embedding_path=ROOT / "data/models/e5",
                        rerank_path=ROOT / "data/models/reranker", _env_file=ROOT / "backend/.env")
    app = create_app(settings)
    with TestClient(app) as client:
        rag, index = app.state.rag, app.state.index
        answer = rag.answer
        traces = {}

        async def collect(message, language, history, visit):
            result = await answer(message, language, history, visit)
            traces[(visit.ids.zone_id, message)] = result.trace
            return result

        rag.answer = collect

        def run(number, case):
            q = case["q"]
            scope = case.get("scope") or {"zone_id": zone}
            request = {"language": case.get("lang", "vi"), "session_id": uuid.uuid4().hex, "context": scope}
            if case.get("previous"):
                client.post("/api/chat", json={**request, "message": case["previous"]}).raise_for_status()
            start = time.perf_counter()
            response = client.post("/api/chat", json={**request, "message": q})
            elapsed = round((time.perf_counter() - start) * 1000, 2)
            response.raise_for_status()
            payload = response.json()
            trace = traces.pop((scope["zone_id"], q))
            retrieved = []
            for hit in trace.get("retrieved", []):
                chunk = index.chunk(hit["chunk_id"])
                retrieved.append({**hit, **{k: chunk.get(k) for k in (
                    "source_id", "source_title", "source_url", "section", "provision", "printed_page",
                    "pdf_page", "zone_id", "topic_id", "item_id", "content")}})
            gold = set(case["sections"])
            def coverage(found):
                matched = gold & {r.get("section") for r in found}
                return (len(matched) / len(gold) if case.get("require_all") else int(bool(matched))) if gold else None

            answer_ok = score_answer({**case, **{"answer": payload["answer"], "mode": payload["mode"],
                                                   "insufficient": payload["insufficient_evidence"]}}, fold)
            cited = [c for c in payload["sources"] if c["cited"]]
            labels = set(re.findall(r"\[(S\d+)\]", payload["answer"]))
            source_match = coverage(cited) == 1
            citation_ok = ((source_match and labels and labels <= {c["label"] for c in cited}
                            and not any(w.startswith("removed_unknown") for w in payload["warnings"])) if gold else not cited)
            zone_ok = (not case.get("target") or any(c.get("section") in gold for c in cited)) if gold else True
            ranked = [i for i, r in enumerate(retrieved, 1) if r.get("section") in gold]
            result = {**case, "id": f"{zone}-{number:02}", "scope_used": scope, "http_ms": elapsed,
                      "timing": response.headers.get("server-timing"), "answer": payload["answer"],
                      "sources": payload["sources"], "warning": payload["warnings"], "mode": payload["mode"],
                      "insufficient": payload["insufficient_evidence"], "retrieved": retrieved,
                      "context": trace.get("context"), "raw_llm": trace.get("raw_llm_response"),
                      "reason": trace.get("reason") or trace.get("llm_error"), "retrieval_query": trace.get("retrieval_query"),
                      "retrieval_info": payload["retrieval"], "llm_model": trace.get("llm_model"),
                      "recall_at_5": coverage(retrieved[:5]), "rank": ranked[0] if ranked else None,
                      "answer_pass": bool(answer_ok), "citation_pass": bool(citation_ok), "zone_pass": zone_ok,
                      "reference_pass": source_match,
                      "pass": bool(answer_ok and citation_ok and zone_ok)}
            print(result["id"], result["mode"], result["pass"], elapsed, flush=True)
            return result

        for zone in args.zone or cases:
            path = args.output / f"{zone}.jsonl"
            existing = read_results(path) if args.resume else {}
            selected = []
            for number, case in enumerate(cases[zone], 1):
                identifier = f"{zone}-{number:02}"
                if args.case and identifier not in args.case:
                    continue
                if not args.case and identifier in existing:
                    continue
                selected.append((number, case))
            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                for result in pool.map(lambda pair: run(*pair), selected):
                    existing[result["id"]] = result
                    temporary = path.with_suffix(".tmp")
                    temporary.write_text("".join(json.dumps(existing[i], ensure_ascii=False) + "\n"
                                                 for i in sorted(existing)), encoding="utf-8")
                    temporary.replace(path)
        datasets = {zone: list(read_results(args.output / f"{zone}.jsonl").values()) for zone in cases}
        all_rows = [row for rows in datasets.values() for row in rows]
        summary = {**{zone: summarize(rows) for zone, rows in datasets.items()}, "total": summarize(all_rows)}
        (args.output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
