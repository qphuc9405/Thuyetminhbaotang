"""Measure retrieval independently of LLM generation on fixed historical gold cases."""
import argparse
import json
from pathlib import Path
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.config import Settings
from app.database.import_store import read_store
from app.database.repository import load_chunks
from app.services.embedding_service import update_chroma
from app.services.query_plan import prepare_question
from app.services.retrieval_service import create_retrieval


def cases():
    folder = ROOT / "tests/evaluation"
    for zone, rows in json.loads((folder / "five_zones_cases.json").read_text()).items():
        for i, row in enumerate(rows):
            if row["sections"] and not row.get("previous"):
                yield {"id": f"{zone}-{i+1:02}", "question": row["q"], "zone": zone,
                       "sections": row["sections"], "groups": [], "require_all": row.get("require_all", False)}
    for row in json.loads((folder / "rag_test_dataset_bridge.json").read_text())["items"]:
        if row["expected_sources"] and not row.get("prior_question"):
            yield {"id": row["test_id"], "question": row["question"], "zone": "bridge", "sections": [],
                   "groups": [[r["chunk_id"] for r in group] for group in row["expected_sources"]], "require_all": True}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with read_store(args.db.resolve()) as db:
        chunks = load_chunks(db)
    rows = list(cases())
    summaries = {}
    for strategy in ("sparse", "body", "historical_passages"):
        settings = Settings(database_url=f"sqlite:///{args.db.resolve()}", embedding_strategy="body" if strategy == "sparse" else strategy,
                            embedding_backend="tfidf" if strategy == "sparse" else "onnx",
                            vector_db_path=args.output / f"chroma-{strategy}", _env_file=None)
        if strategy != "sparse":
            print("building", strategy, flush=True)
            build = update_chroma(settings, chunks)
            (args.output / f"build-{strategy}.json").write_text(json.dumps(build, indent=2))
        index = create_retrieval(settings, chunks)
        if strategy != "sparse" and index.dense is None:
            raise RuntimeError("Dense retrieval did not initialize")
        results = []
        for row in rows:
            question = prepare_question(row["question"]).canonical
            start = time.perf_counter()
            hits, info = index.search(question, k=10, focus=None)
            found = [index.chunk(h.chunk_id) for h in hits]
            def relevant(chunk):
                return chunk.get("section") in row["sections"] if row["sections"] else any(
                    chunk["chunk_id"] in group for group in row["groups"])
            rank = next((i for i, chunk in enumerate(found, 1) if relevant(chunk)), None)
            top = found[:5]
            if row["groups"]:
                recall = statistics.mean(bool(set(g) & {c["chunk_id"] for c in top}) for g in row["groups"])
            else:
                matched = set(row["sections"]) & {c.get("section") for c in top}
                recall = len(matched) / len(row["sections"]) if row["require_all"] else float(bool(matched))
            results.append({**row, "recall_at_5": recall, "rank": rank,
                            "milliseconds": (time.perf_counter()-start)*1000,
                            "top_ids": [h.chunk_id for h in hits[:5]], "mode": info.get("mode")})
        summaries[strategy] = {"questions": len(results), "recall_at_5": statistics.mean(r["recall_at_5"] for r in results),
            "mrr_at_10": statistics.mean(1/r["rank"] if r["rank"] else 0 for r in results),
            "median_ms": statistics.median(r["milliseconds"] for r in results)}
        (args.output / f"retrieval-{strategy}.json").write_text(json.dumps(results, ensure_ascii=False, indent=2))
        print(strategy, summaries[strategy], flush=True)
    (args.output / "summary.json").write_text(json.dumps(summaries, indent=2))


if __name__ == "__main__":
    main()
