#!/usr/bin/env python3
"""Đo NGOẠI TUYẾN (không gọi LLM, không tốn quota) phần truy xuất của hội thoại nhiều lượt.

    python scripts/run_conversation_gate_eval.py [--only C01 C05] [--out /tmp/gate] [--env KEY=VALUE ...]

Dựng app thật (kho, chỉ mục, ContextManager, lịch sử hội thoại trong runtime DB tạm) nhưng thay model bằng
một MockTransport luôn trả statements rỗng. Với mỗi lượt của tests/evaluation/conversation_cases.json:
  - gate: lượt có tới được model không (False = bị chặn ở cổng bằng chứng hoặc bước trước đó)
  - ctx_terms: mọi nhóm expect_terms có xuất hiện trong ngữ cảnh gửi model không (proxy recall ngữ cảnh)
  - history_turns: số tin nhắn lịch sử gửi model; retrieval_query: truy vấn truy xuất thực dùng
Câu trả lời mock là "không đủ căn cứ", nên lịch sử của lượt sau chỉ có ích ở phần câu hỏi của khách.
Đây là chẩn đoán truy xuất/ngữ cảnh; chất lượng câu trả lời vẫn cần run_conversation_eval.py.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
CALLER_CWD = Path.cwd()  # --out tương đối tính theo thư mục người chạy, trước khi chdir
os.chdir(ROOT / "backend")  # .env dùng đường dẫn tương đối theo thư mục backend


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="+")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--env", nargs="*", default=[], help="Ghi đè cấu hình, vd. RAG_QUERY_REWRITE=false")
    a = ap.parse_args()
    if a.out:
        a.out = (CALLER_CWD / a.out).resolve()  # script đã đổi thư mục làm việc sang backend/
    for kv in a.env:
        key, _, value = kv.partition("=")
        os.environ[key] = value
    os.environ["REQUIRE_TICKET_ACCESS"] = "false"
    from fastapi.testclient import TestClient
    from app.config import Settings
    from app.main import create_app
    from app.services.llm_service import LLMService
    from app.services.text_utils import fold

    calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        calls.append(body)
        content = json.dumps({"statements": [], "used_images": []})
        if body.get("stream"):
            # Mẩu SSE kiểu Groq cho nhánh stream.
            text = "data: " + json.dumps({"choices": [{"delta": {"content": content}}]}) + "\n\ndata: [DONE]\n\n"
            return httpx.Response(200, text=text, headers={"content-type": "text/event-stream"})
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}], "message": {"content": content}})

    tmp = Path(tempfile.mkdtemp(prefix="gate-eval-"))
    settings = Settings(runtime_db_path=tmp / "runtime.db", require_ticket_access=False)
    llm = LLMService(settings, transport=httpx.MockTransport(handler))
    app = create_app(settings, llm=llm)
    convs = json.loads((ROOT / "tests/evaluation/conversation_cases.json").read_text(encoding="utf-8"))["conversations"]
    if a.only:
        convs = [c for c in convs if c["id"] in a.only or any(t["id"] in a.only for t in c["turns"])]
    rows = []
    with TestClient(app) as client:
        rag = app.state.rag
        original = rag.answer
        last_trace: dict = {}

        async def traced(*args, **kwargs):
            result = await original(*args, **kwargs)
            last_trace.clear()
            last_trace.update(result.trace)
            return result

        rag.answer = traced
        for conv in convs:
            session = f"gate-{conv['id'].lower()}"
            for turn in conv["turns"]:
                calls.clear()
                r = client.post("/api/chat", json={"message": turn["q"], "language": turn["language"],
                                                   "session_id": session, "context": turn["context"]})
                body = calls[-1] if calls else None
                user_msg = body["messages"][-1]["content"] if body else ""
                ctx = last_trace.get("llm_context") or ""
                text = fold(ctx)
                groups = turn["expect_terms"]
                ok_terms = all(any(fold(x) in text for x in g) for g in groups) if groups else None
                history = [m for m in (body["messages"][1:-1] if body else [])]
                rows.append({
                    "id": turn["id"], "kind": turn["kind"], "answerable": turn["answerable"], "status": r.status_code,
                    "gate": body is not None, "reason": last_trace.get("reason"), "mode": last_trace.get("mode"),
                    "ctx_terms": ok_terms, "history_turns": len(history),
                    "retrieval_query": last_trace.get("retrieval_query"),
                    "rewrite_query": last_trace.get("rewrite_query"),
                    "subject_line": bool(re.search(r"CONVERSATION SUBJECT", user_msg)),
                    "history": [m["content"][:120] for m in history],
                })
                x = rows[-1]
                print(f"{x['id']:7} {x['kind']:16} gate={str(x['gate']):5} ctx_terms={str(x['ctx_terms']):5} "
                      f"hist={x['history_turns']} reason={x['reason'] or ''} rq={str(x['retrieval_query'])[:70]!r}")
    ans = [r for r in rows if r["answerable"]]
    fol = [r for r in ans if not r["id"].endswith("-1")]
    def rate(xs, key): return f"{sum(bool(x[key]) for x in xs)}/{len(xs)}"
    summary = {
        "answerable_gate": rate(ans, "gate"), "answerable_ctx_terms": rate(ans, "ctx_terms"),
        "followup_gate": rate(fol, "gate"), "followup_ctx_terms": rate(fol, "ctx_terms"),
        "unanswerable_blocked_or_no_terms": f"{sum(not r['gate'] for r in rows if not r['answerable'])}/"
                                            f"{sum(not r['answerable'] for r in rows)}",
        "by_kind_ctx_terms": {k: rate([r for r in ans if r["kind"] == k], "ctx_terms") for k in sorted({r['kind'] for r in ans})},
        "reasons": dict(Counter(r["reason"] for r in rows if not r["gate"])),
        "missing_ctx_terms": [r["id"] for r in ans if not r["ctx_terms"]],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    if a.out:
        a.out.mkdir(parents=True, exist_ok=True)
        (a.out / "gate_rows.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        (a.out / "gate_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
