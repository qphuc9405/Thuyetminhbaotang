"""Regression-test recorded real LLM output through the current API validators.

This makes no new LLM request and is NOT a generation-quality or latency run.
Refuse a replay if the retrieved LLM context differs from the original run.
"""
import argparse
import json
from pathlib import Path
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from fastapi.testclient import TestClient
from app.config import Settings
from app.main import create_app
from app.services.llm_service import LLMResult


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--db", type=Path, required=True)
    p.add_argument("--vector", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--only", nargs="+", required=True)
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    class RecordedLLM:
        raw = None
        async def chat(self, *a, **kw):
            assert self.raw, "A replay requires recorded model output"
            return LLMResult(self.raw, "recorded-real-output", 0, 1)
    llm = RecordedLLM()
    settings = Settings(_env_file=None, database_url=f"sqlite:///{args.db.resolve()}",
        vector_db_path=args.vector.resolve(), runtime_db_path=args.output / "sessions.db",
        rag_guide_mode=True, chat_cache_ttl_s=0, ollama_model="qwen2.5:7b")
    app = create_app(settings, llm=llm)
    results = []
    with TestClient(app) as client:
        assert app.state.index.dense is not None
        original = app.state.rag.answer
        traces = []
        async def capture(*a, **kw):
            result = await original(*a, **kw)
            traces.append(result.trace)
            return result
        app.state.rag.answer = capture
        for line in args.input.read_text().splitlines():
            row = json.loads(line)
            if row["id"] not in args.only:
                continue
            assert not row.get("previous"), "Replay independent cases only"
            llm.raw = row["trace"]["raw_llm_response"]
            request = {"message": row["q"], "language": row.get("lang", "vi"), "session_id": uuid4().hex}
            if row.get("zone"):
                request["context"] = {"zone_id": row["zone"]}
            payload = client.post("/api/chat", json=request).raise_for_status().json()
            assert traces[-1]["llm_context"] == row["trace"]["llm_context"], "Context changed; cannot reuse model output"
            results.append({"id": row["id"], "question": row["q"], "original_payload": row["payload"],
                "current_payload": payload, "context_identical": True,
                "kind": "recorded_llm_replay_no_new_generation", "trace": traces[-1]})
            print(row["id"], payload["mode"], payload["insufficient_evidence"], payload["answer"], flush=True)
    assert {row["id"] for row in results} == set(args.only)
    (args.output / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
