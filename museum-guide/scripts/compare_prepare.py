#!/usr/bin/env python3
"""Bước 1 của so sánh model: chạy luồng RAG thật với LLM giả để LƯU SẴN prompt (tư liệu + yêu cầu) cho từng câu hỏi.

Mọi model sau đó nhận y hệt prompt này, nên khác biệt điểm chỉ do model. Không gọi API, không tốn tiền.
Tắt agent và các lượt gọi phụ. Câu ngoài kho được mở cổng bằng chứng (bình thường app chặn trước khi gọi model),
để đo chính model có biết từ chối hay không.

    cd museum-guide/backend && ../../.venv/bin/python ../scripts/compare_prepare.py
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
QUESTIONS = ROOT / "tests/evaluation/model_compare_questions.json"
PROMPTS = ROOT / "tests/evaluation/model_compare_prompts.jsonl"


def capture(items: list[dict]) -> list[dict]:
    os.environ.update(REQUIRE_TICKET_ACCESS="false", RAG_AGENT_MODE="off", MUSEUM_ROUTER="off", MUSEUM_CONCIERGE="off",
                      LLM_PROVIDER="ollama_cloud", OLLAMA_API_KEY="khong-dung", LLM_GPU_HOST="", OFFLINE_MODE="false",
                      RAG_QUERY_REWRITE="false", RAG_GUIDE_MODE="true", GROQ_API_KEY="", GEMINI_API_KEY="")
    import httpx
    from fastapi.testclient import TestClient
    from app.config import Settings
    from app.main import create_app
    from app.services.llm_service import LLMService

    calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"statements": [], "used_images": []}'}}]})

    tmp = Path(tempfile.mkdtemp(prefix="so-sanh-"))
    s = Settings(runtime_db_path=tmp / "runtime.db", operations_database_url=None, chat_prewarm=False, chat_cache_ttl_s=0)
    app = create_app(s, llm=LLMService(s, transport=httpx.MockTransport(handler)))
    out = []
    with TestClient(app) as client:
        rag = app.state.rag
        original, gate, last = rag.answer, rag._evidence_ok, {}

        async def traced(*a, **k):
            r = await original(*a, **k)
            last.clear()
            last.update(r.trace)
            return r

        rag.answer = traced
        for it in items:
            calls.clear()
            last.clear()
            rag._evidence_ok = gate if it["answerable"] else (lambda *_a, **_k: True)
            payload = {"message": it["question"], "language": it["language"], "session_id": f"ss-{uuid4().hex[:12]}"}
            if it.get("context"):
                payload["context"] = it["context"]
            client.post("/api/chat", json=payload).raise_for_status()
            main = [c for c in calls if "CONTEXT" in c["messages"][-1]["content"]]
            try:
                passages = [{"label": p["source"], "text": p["content"]} for p in json.loads(last.get("llm_context") or "{}").get("passages", [])]
            except ValueError:
                passages = []
            out.append({"id": it["id"], "messages": main[0]["messages"] if main else None, "passages": passages,
                        "reason": last.get("reason")})
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--questions", type=Path, default=QUESTIONS)
    p.add_argument("--out", type=Path, default=PROMPTS)
    a = p.parse_args()
    items = json.loads(a.questions.read_text(encoding="utf-8"))["questions"]
    rows = capture(items)
    a.out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"Đã lưu {sum(bool(r['messages']) for r in rows)}/{len(rows)} prompt vào {a.out}")
    for r in rows:
        if not r["messages"]:
            print("  thiếu:", r["id"], r["reason"])


if __name__ == "__main__":
    main()
