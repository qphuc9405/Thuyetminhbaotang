"""Real Ollama/API visitor scenarios; automatic checks are diagnostics, not expert review."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import statistics
import sys
import time
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from fastapi.testclient import TestClient
from app.config import Settings
from app.main import create_app
from app.services.text_utils import fold


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db", type=Path, required=True)
    p.add_argument("--vector", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--model", default="qwen2.5:3b")
    p.add_argument("--provider", choices=["ollama", "groq"], default="ollama")
    p.add_argument("--strategy", choices=["body", "historical_passages"], default="body")
    p.add_argument("--guide", action="store_true")
    p.add_argument("--online", action="store_true", help="Allow explicitly selected cloud inference")
    p.add_argument("--only", nargs="+")
    p.add_argument("--delay-seconds", type=float, default=0, help="Pause between scenarios for cloud token quotas")
    args = p.parse_args()
    cases = json.loads((ROOT / "tests/evaluation/first_visit_cases.json").read_text())
    if args.only:
        unknown = set(args.only) - {case["id"] for case in cases}
        if unknown:
            p.error(f"Unknown case IDs: {sorted(unknown)}")
    args.output.mkdir(parents=True, exist_ok=True)
    settings = Settings(llm_provider=args.provider, groq_model=args.model,
        groq_api_key=Settings().groq_api_key if args.provider == "groq" else "",
        llm_max_retries=Settings().llm_max_retries if args.provider == "groq" else 0,
        offline_mode=not args.online, database_url=f"sqlite:///{args.db.resolve()}", vector_db_path=args.vector.resolve(),
        runtime_db_path=args.output / "sessions.db", ollama_model=args.model, rag_guide_mode=args.guide,
        embedding_strategy=args.strategy, chat_cache_ttl_s=0, _env_file=None)
    app = create_app(settings)
    results = []
    with TestClient(app) as client:
        if app.state.index.dense is None:
            raise RuntimeError("Vector index unavailable; refusing to label a sparse run as vector-tested")
        traces = []
        original = app.state.rag.answer
        async def collect(*a, **kw):
            result = await original(*a, **kw)
            traces.append(result.trace)
            return result
        app.state.rag.answer = collect
        for case in cases:
            if args.only and case["id"] not in args.only:
                continue
            if results and args.delay_seconds > 0:
                time.sleep(args.delay_seconds)
            request = {"session_id": uuid4().hex, "language": case.get("lang", "vi")}
            if case.get("zone"):
                request["context"] = {"zone_id": case["zone"]}
            if case.get("previous"):
                client.post("/api/chat", json={**request, "message": case["previous"]}).raise_for_status()
            start = time.perf_counter()
            response = client.post("/api/chat", json={**request, "message": case["q"]})
            response.raise_for_status()
            payload = response.json()
            elapsed = time.perf_counter()-start
            answer = fold(payload["answer"])
            expected = payload["insufficient_evidence"] if case.get("abstain") else (
                not payload["insufficient_evidence"] and payload["mode"] != "extractive_fallback" and
                all(any(fold(term) in answer for term in group) for group in case.get("terms", [])))
            cited = set(re.findall(r"\[(S\d+)\]", payload["answer"]))
            valid_labels = {s["label"] for s in payload["sources"]}
            row = {**case, "model": args.model, "seconds": round(elapsed, 3), "automatic_pass": bool(expected),
                   "citation_labels_valid": cited <= valid_labels, "payload": payload, "trace": traces[-1]}
            results.append(row)
            with (args.output / "answers.jsonl").open("a") as f:
                f.write(json.dumps(row, ensure_ascii=False)+"\n")
            print(case["id"], payload["mode"], bool(expected), round(elapsed, 2), payload["answer"][:130], flush=True)
    report = {"model": args.model, "strategy": args.strategy, "guide": args.guide, "cases": len(results),
        "automatic_pass": sum(r["automatic_pass"] for r in results),
        "median_seconds": statistics.median(r["seconds"] for r in results),
        "archive_sha256": hashlib.sha256(args.db.read_bytes()).hexdigest(),
        "note": "Term matching does not establish semantic correctness or natural guide style; read answers.jsonl."}
    (args.output / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    (args.output / "transcript.txt").write_text("\n\n".join(
        f"{r['id']} | {r['seconds']} s | {r['payload']['mode']}\nKHÁCH: {r['q']}\nHƯỚNG DẪN: {r['payload']['answer']}\n"
        f"NGUỒN: {', '.join(s['chunk_id'] for s in r['payload']['sources'])}" for r in results))
    print(report, flush=True)


if __name__ == "__main__":
    main()
