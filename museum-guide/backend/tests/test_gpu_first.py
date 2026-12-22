"""Máy GPU riêng (Ollama qua đường hầm SSH) được gọi trước Groq/Gemini; mất máy thì tự chuyển sang cloud."""
from __future__ import annotations

import asyncio
import json

import httpx
from pydantic import SecretStr

from app.services import llm_service as ls
from app.services.llm_service import LLMService

GPU = "http://llm-tunnel:11434"


def cfg(settings, **extra):
    return settings.model_copy(update={"llm_provider": "groq", "groq_api_key": SecretStr("fake-groq-test-key"),
                                       "llm_max_retries": 0, "llm_gpu_host": GPU, **extra})


def groq_ok(content='{"answer":"từ Groq"}'):
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


def run(coro):
    return asyncio.run(coro)


def test_gpu_answers_first_and_groq_is_not_called(settings):
    calls = []

    def handler(request):
        calls.append(request.url.host)
        if request.url.host == "llm-tunnel":
            assert request.headers["host"] == "localhost"   # Ollama trả 403 với Host khác localhost
            body = json.loads(request.content)
            assert body["model"] == "qwen3:4b-instruct-2507-q4_K_M" and body["think"] is False and body["format"]
            return httpx.Response(200, json={"message": {"content": '{"answer":"từ GPU"}'}, "eval_count": 7})
        return groq_ok()

    svc = LLMService(cfg(settings), transport=httpx.MockTransport(handler))
    r = run(svc.chat([{"role": "user", "content": "Cầu dài bao nhiêu?"}]))
    assert r.model == "gpu:qwen3:4b-instruct-2507-q4_K_M" and "từ GPU" in r.content
    assert calls == ["llm-tunnel"]


def test_gpu_down_falls_back_to_groq_and_is_skipped_until_retry_window(settings, monkeypatch):
    calls = []
    clock = [1000.0]
    monkeypatch.setattr(ls.time, "monotonic", lambda: clock[0])

    def handler(request):
        calls.append(request.url.host)
        if request.url.host == "llm-tunnel":
            raise httpx.ConnectError("máy Spot đã bị thu hồi")
        return groq_ok()

    svc = LLMService(cfg(settings, llm_gpu_retry_s=60), transport=httpx.MockTransport(handler))
    assert "từ Groq" in run(svc.chat([{"role": "user", "content": "a"}])).content
    assert calls == ["llm-tunnel", "api.groq.com"]
    assert svc.gpu_status() == {"configured": True, "model": "qwen3:4b-instruct-2507-q4_K_M", "up": False}

    calls.clear(); clock[0] += 30           # còn trong 60 giây: không thử lại máy GPU, đi thẳng Groq
    run(svc.chat([{"role": "user", "content": "b"}]))
    assert calls == ["api.groq.com"]

    calls.clear(); clock[0] += 31           # hết 60 giây: thử lại máy GPU trước
    run(svc.chat([{"role": "user", "content": "c"}]))
    assert calls[0] == "llm-tunnel"


def test_gpu_streams_cumulative_draft(settings):
    pieces = ['{"answer":', '"Cầu Hiền', ' Lương"}']
    body = "".join(json.dumps({"message": {"content": p}, "done": False}) + "\n" for p in pieces)
    body += json.dumps({"message": {"content": ""}, "done": True, "eval_count": 3}) + "\n"

    def handler(request):
        assert request.url.host == "llm-tunnel" and json.loads(request.content)["stream"] is True
        assert request.headers["host"] == "localhost"
        return httpx.Response(200, content=body.encode(), headers={"content-type": "application/x-ndjson"})

    seen = []
    svc = LLMService(cfg(settings), transport=httpx.MockTransport(handler))
    r = run(svc.chat([{"role": "user", "content": "x"}], on_progress=seen.append))
    assert seen == ['{"answer":', '{"answer":"Cầu Hiền', '{"answer":"Cầu Hiền Lương"}']
    assert r.content == '{"answer":"Cầu Hiền Lương"}'


def test_gpu_error_status_or_empty_answer_falls_back(settings):
    for gpu_reply in (httpx.Response(500, text="CUDA out of memory"), httpx.Response(200, json={"message": {"content": "  "}})):
        def handler(request, reply=gpu_reply):
            return reply if request.url.host == "llm-tunnel" else groq_ok()
        svc = LLMService(cfg(settings), transport=httpx.MockTransport(handler))
        assert "từ Groq" in run(svc.chat([{"role": "user", "content": "x"}])).content


def test_without_gpu_host_nothing_changes(settings):
    hosts = []

    def handler(request):
        hosts.append(request.url.host)
        return groq_ok()

    svc = LLMService(cfg(settings, llm_gpu_host=""), transport=httpx.MockTransport(handler))
    run(svc.chat([{"role": "user", "content": "x"}]))
    assert hosts == ["api.groq.com"] and svc.gpu_status() == {"configured": False}


def test_gpu_draft_failing_source_check_is_rewritten_by_groq(settings, monkeypatch):
    """Model nhỏ trên máy GPU trích nguồn sai → kiểm nguồn từ chối → làm lại lượt đó bằng Groq, không trả lời từ chối."""
    from fastapi.testclient import TestClient
    import app.services.llm_service as ls
    from app.main import create_app

    async def _n(*a, **k): return None
    monkeypatch.setattr(ls.asyncio, "sleep", _n)
    s = settings.model_copy(update=dict(llm_provider="groq", groq_api_key=SecretStr("fake-groq-test-key"),
                                        llm_gpu_host="http://llm-tunnel:11434", rag_agent_mode="off"))
    bad = json.dumps({"answer": "Cột cờ được dựng năm 1999 [S99].", "used_sources": ["S99"], "used_images": [],
                      "insufficient_evidence": False, "confidence": "high"}, ensure_ascii=False)
    good = json.dumps({"answer": "Cột cờ đầu tiên cao 12 m [S1].", "used_sources": ["S1"], "used_images": [],
                       "insufficient_evidence": False, "confidence": "high"}, ensure_ascii=False)
    calls = []

    def handler(request):
        calls.append(request.url.host)
        if request.url.host == "llm-tunnel":
            return httpx.Response(200, json={"message": {"content": bad}, "done": True})
        return httpx.Response(200, json={"choices": [{"message": {"content": good}}]})

    app = create_app(s, llm=LLMService(s, transport=httpx.MockTransport(handler)))
    with TestClient(app) as c:
        r = c.post("/api/chat", json={"message": "Ngày 8-10-1954 phía Bắc dựng cột cờ đầu tiên cao bao nhiêu mét?",
                                      "language": "vi", "session_id": "gpu-retry"})
    body = r.json()
    assert r.status_code == 200 and not body["insufficient_evidence"] and "12 m" in body["answer"]
    assert calls[0] == "llm-tunnel" and "llm-tunnel" not in calls[1:]  # lần làm lại không gọi máy GPU nữa
    assert body["retrieval"]["llm_model"] == "openai/gpt-oss-120b"


def test_gpu_answer_that_passes_checks_is_kept(settings, monkeypatch):
    from fastapi.testclient import TestClient
    import app.services.llm_service as ls
    from app.main import create_app

    async def _n(*a, **k): return None
    monkeypatch.setattr(ls.asyncio, "sleep", _n)
    s = settings.model_copy(update=dict(llm_provider="groq", groq_api_key=SecretStr("fake-groq-test-key"),
                                        llm_gpu_host="http://llm-tunnel:11434", rag_agent_mode="off"))
    good = json.dumps({"answer": "Cột cờ đầu tiên cao 12 m [S1].", "used_sources": ["S1"], "used_images": [],
                       "insufficient_evidence": False, "confidence": "high"}, ensure_ascii=False)
    calls = []

    def handler(request):
        calls.append(request.url.host)
        assert request.url.host == "llm-tunnel", "không được gọi Groq khi máy GPU trả lời đạt"
        return httpx.Response(200, json={"message": {"content": good}, "done": True})

    app = create_app(s, llm=LLMService(s, transport=httpx.MockTransport(handler)))
    with TestClient(app) as c:
        r = c.post("/api/chat", json={"message": "Ngày 8-10-1954 phía Bắc dựng cột cờ đầu tiên cao bao nhiêu mét?",
                                      "language": "vi", "session_id": "gpu-keep"})
    body = r.json()
    assert not body["insufficient_evidence"] and body["retrieval"]["llm_model"].startswith("gpu:")
