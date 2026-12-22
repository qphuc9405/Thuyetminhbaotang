"""Stream câu trả lời: bản nháp hiện dần, câu chính thức vẫn qua đủ bước kiểm nguồn (mock transport, không gọi Groq thật)."""
import asyncio
import json

import httpx
import pytest
from pydantic import SecretStr

from app.config import Settings
from app.services.guide_response import partial_answer_text
from app.services.llm_service import LLMService

QUESTION = "Ngày 8-10-1954 phía Bắc dựng cột cờ đầu tiên cao bao nhiêu mét?"


@pytest.fixture(autouse=True)
def nosleep(monkeypatch):
    import app.services.llm_service as ls
    async def _n(*a, **k): return None
    monkeypatch.setattr(ls.asyncio, "sleep", _n)


def groq_settings():
    return Settings(_env_file=None, llm_provider="groq", groq_api_key=SecretStr("fake-groq-test-key"), llm_max_retries=1)


def sse_body(*packets):
    return "".join(f"data: {json.dumps(p, ensure_ascii=False)}\n\n" for p in packets) + "data: [DONE]\n\n"


def groq_delta(content=None, reasoning=None):
    delta = {k: v for k, v in (("content", content), ("reasoning", reasoning)) if v is not None}
    return {"choices": [{"index": 0, "delta": delta}]}


def ndjson_stream(content: str, pieces: int = 6):
    """Phản hồi Ollama NDJSON chia `content` thành nhiều mẩu."""
    size = max(1, len(content) // pieces)
    chunks = [content[i:i + size] for i in range(0, len(content), size)]
    lines = [{"message": {"role": "assistant", "content": c}, "done": False} for c in chunks]
    lines.append({"message": {"role": "assistant", "content": ""}, "done": True})
    body = "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines)

    def respond(request):
        assert json.loads(request.content)["stream"] is True
        return httpx.Response(200, content=body.encode(), headers={"content-type": "application/x-ndjson"})
    return respond


def events(response):
    out = []
    for block in response.text.split("\n\n"):
        if not block.strip():
            continue
        name = next(line[6:].strip() for line in block.splitlines() if line.startswith("event:"))
        data = "\n".join(line[5:].strip() for line in block.splitlines() if line.startswith("data:"))
        out.append((name, json.loads(data)))
    return out


def test_partial_answer_text_reads_truncated_json_without_labels_or_codes():
    raw = ('{"statements":[{"evidence":["S1.2"],"text":"C\\u1ea7u Hi\\u1ec1n L\\u01b0\\u01a1ng [S1] d\\u00e0i 178 m.\\n'
           'Hai bờ \\"chia cắt\\" [S1, S2]."},{"evidence":["S2"],"text":"Cột cờ [S')
    assert partial_answer_text(raw) == 'Cầu Hiền Lương dài 178 m.\nHai bờ "chia cắt".\n\nCột cờ'
    assert partial_answer_text(raw + "2") == partial_answer_text(raw)
    # escape \u còn dở ở cuối: dừng trước nó, không đoán ký tự
    assert partial_answer_text('{"answer":"Xin ch\\u00') == "Xin ch"
    legacy = '{"answer":"Cột cờ cao 12 m [S1].","used_sources":["S1"],"used_images":["I1"],"confidence":"high"}'
    assert partial_answer_text(legacy) == "Cột cờ cao 12 m."
    only_codes = '{"statements":[{"evidence":["S1.1","S2.3"],"te'
    assert partial_answer_text(only_codes) == ""
    assert partial_answer_text("") == "" and partial_answer_text("```json\n{") == ""


def test_groq_stream_sends_stream_flag_and_reports_cumulative_text_without_reasoning():
    seen, progress = {}, []
    final = '{"answer":"Cầu dài [S1]."}'

    def handler(request):
        seen["body"] = json.loads(request.content)
        body = sse_body(groq_delta(reasoning="suy luận nội bộ"), groq_delta('{"answer":"Cầu'),
                        groq_delta(" dài [S1]."), groq_delta(reasoning="bí mật"), groq_delta('"}'),
                        {"choices": [], "x_groq": {"usage": {}}})
        return httpx.Response(200, content=body.encode(), headers={"content-type": "text/event-stream"})

    service = LLMService(groq_settings(), transport=httpx.MockTransport(handler))
    result = asyncio.run(service.chat([{"role": "user", "content": "Hỏi"}], output_schema={"type": "object"},
                                      on_progress=progress.append))
    # JSON mode của Groq gom cả câu trả lời thành một mẩu khi stream → stream thì không gửi response_format.
    assert seen["body"]["stream"] is True and "response_format" not in seen["body"]
    assert progress == ['{"answer":"Cầu', '{"answer":"Cầu dài [S1].', final]
    assert result.content == final
    assert not any("suy luận" in p or "bí mật" in p for p in progress)
    assert "bí mật" not in result.content


def test_groq_stream_broken_json_is_retried_once_without_stream_in_json_mode():
    bodies = []

    def handler(request):
        body = json.loads(request.content)
        bodies.append(body)
        if body["stream"]:
            return httpx.Response(200, content=sse_body(groq_delta('{"answer":"Cầu dài'), groq_delta(' [S1]')).encode(),
                                  headers={"content-type": "text/event-stream"})
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"answer":"ok"}'}}]})

    progress = []
    service = LLMService(groq_settings(), transport=httpx.MockTransport(handler))
    result = asyncio.run(service.chat([{"role": "user", "content": "Hỏi"}], on_progress=progress.append))
    assert result.content == '{"answer":"ok"}'
    assert len(bodies) == 2
    assert bodies[0]["stream"] is True and "response_format" not in bodies[0]
    assert "Return only valid JSON" in bodies[0]["messages"][0]["content"]  # hợp đồng JSON vẫn trong prompt
    assert bodies[1]["stream"] is False and bodies[1]["response_format"] == {"type": "json_object"}
    assert progress == ['{"answer":"Cầu dài', '{"answer":"Cầu dài [S1]']  # lần gọi lại không đẩy bản nháp


def test_groq_stream_error_packet_is_retried():
    calls = []

    def handler(request):
        calls.append(1)
        if len(calls) == 1:
            body = sse_body(groq_delta('{"answer":"Nh'), {"error": {"message": "overloaded"}})
        else:
            body = sse_body(groq_delta('{"answer":"ok"}'))
        return httpx.Response(200, content=body.encode(), headers={"content-type": "text/event-stream"})

    progress = []
    service = LLMService(groq_settings(), transport=httpx.MockTransport(handler))
    result = asyncio.run(service.chat([{"role": "user", "content": "Hỏi"}], on_progress=progress.append))
    assert result.content == '{"answer":"ok"}' and result.attempts == 2
    assert progress == ['{"answer":"Nh', '{"answer":"ok"}']  # lần thử lại bắt đầu lại từ chuỗi rỗng


def test_stream_endpoint_sends_deltas_then_verified_done(client):
    content = json.dumps({"answer": "Cột cờ đầu tiên cao 12 m [S1].", "used_sources": ["S1"], "used_images": [],
                          "insufficient_evidence": False, "confidence": "high"}, ensure_ascii=False)
    client.fake.llm_script.append(ndjson_stream(content))
    r = client.post("/api/chat/stream", json={"message": QUESTION, "language": "vi", "session_id": "stream1"})
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/event-stream")
    assert r.headers["cache-control"] == "no-store" and r.headers["x-accel-buffering"] == "no"
    evs = events(r)
    deltas = [d["text"] for name, d in evs if name == "delta"]
    assert len(deltas) >= 2 and evs[-1][0] == "done"
    draft = "".join(deltas)
    assert "[S" not in draft and draft == "Cột cờ đầu tiên cao 12 m."
    done = evs[-1][1]
    assert done["answer"].startswith(draft.rstrip(".")) and "[S1]" in done["answer"]
    assert done["sources"] and not done["insufficient_evidence"] and done["mode"] == "llm"
    assert "server_timing" in done
    from app.database import repository as R
    with client.app.state.runtime_sessions() as db:  # nhật ký chat nằm trong CSDL runtime (PostgreSQL hoặc SQLite)
        msgs = R.recent_messages(db, "stream1")
    assert [m["role"] for m in msgs] == ["user", "assistant"] and msgs[1]["content"] == done["answer"]


def test_stream_endpoint_draft_with_invalid_sources_ends_in_refusal(client):
    content = json.dumps({"answer": "Cột cờ được dựng năm 1999 [S99].", "used_sources": ["S99"], "used_images": [],
                          "insufficient_evidence": False, "confidence": "high"}, ensure_ascii=False)
    client.fake.llm_script.append(ndjson_stream(content))
    r = client.post("/api/chat/stream", json={"message": "Cột cờ Hiền Lương dựng khi nào?", "language": "vi", "session_id": "stream2"})
    evs = events(r)
    assert any(name == "delta" for name, _ in evs)  # bản nháp đã hiện…
    name, done = evs[-1]
    assert name == "done" and done["insufficient_evidence"] is True and done["sources"] == []  # …nhưng câu chính thức là từ chối
    assert "1999" not in done["answer"]


def test_stream_endpoint_reports_app_error(client):
    rag = client.app.state.rag

    async def failing(*_a, **_k):
        from app.core.exceptions import LLMUnavailable
        raise LLMUnavailable("Dịch vụ AI tạm thời không khả dụng.", code="llm_unavailable")
    original = rag.answer
    rag.answer = failing
    try:
        evs = events(client.post("/api/chat/stream", json={"message": QUESTION, "language": "vi", "session_id": "stream3"}))
    finally:
        rag.answer = original
    assert evs == [("error", {"error": {"code": "llm_unavailable", "message": "Dịch vụ AI tạm thời không khả dụng."}})]


def test_stream_endpoint_keeps_ticket_gate_and_body_limit(settings, fake, monkeypatch):
    from fastapi.testclient import TestClient
    from app.api import accounts
    from app.main import create_app
    monkeypatch.setattr(accounts, "access_state", lambda request, db: {"allowed": False, "account": None, "reason": "login_required"})
    gated = settings.model_copy(update={"require_ticket_access": True})
    with TestClient(create_app(gated, llm=LLMService(gated, transport=httpx.MockTransport(fake.llm_handler)))) as c:
        r = c.post("/api/chat/stream", json={"message": QUESTION, "language": "vi", "session_id": "gate"})
        assert r.status_code == 401 and r.json()["error"]["code"] == "login_required"
    with TestClient(create_app(settings, llm=LLMService(settings, transport=httpx.MockTransport(fake.llm_handler)))) as c:
        big = "x" * (settings.max_request_bytes + 10)
        r = c.post("/api/chat/stream", content=big, headers={"content-type": "application/json"})
        assert r.status_code == 413
