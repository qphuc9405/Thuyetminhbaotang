"""Gemini (API tương thích OpenAI) và tự chuyển qua lại Groq ↔ Gemini khi hết hạn mức (429)."""
from __future__ import annotations

import asyncio
import json

import httpx
import pytest
from pydantic import SecretStr

from app.services.llm_service import LLMService, _retry_delay

GEMINI_PATH = "/v1beta/openai/chat/completions"
GROQ_PATH = "/openai/v1/chat/completions"


def cloud(settings, provider="groq", **extra):
    return settings.model_copy(update={"llm_provider": provider, "groq_api_key": SecretStr("fake-groq-test-key"),
                                       "gemini_api_key": SecretStr("fake-gemini-test-key"), "llm_max_retries": 1,
                                       **extra})


def ok(content='{"answer":"x"}'):
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


def gemini_429(delay="40s"):
    return httpx.Response(429, json=[{"error": {"code": 429, "status": "RESOURCE_EXHAUSTED", "details": [
        {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": delay}]}}])


def test_retry_delay_parser():
    assert _retry_delay('{"retryDelay": "37s"}') == 37
    assert _retry_delay("Please retry in 12.5s.") == 12.5
    assert _retry_delay("no hint") == 0


def test_gemini_wire_format_key_and_reasoning(settings):
    seen = []

    def handler(request):
        seen.append((request.url.path, request.headers["authorization"], json.loads(request.content)))
        return ok()

    s = cloud(settings, "gemini", groq_api_key=SecretStr(""))
    res = asyncio.run(LLMService(s, transport=httpx.MockTransport(handler)).chat(
        [{"role": "user", "content": "hi"}], max_tokens=900, reasoning_effort="medium"))
    path, auth, body = seen[0]
    assert path == GEMINI_PATH and auth == "Bearer fake-gemini-test-key"
    assert body["model"] == "gemini-3.5-flash-lite" and body["response_format"] == {"type": "json_object"}
    # Mức suy luận Gemini lấy từ GEMINI_REASONING_EFFORT, max_tokens cộng phần dành cho suy luận.
    assert body["reasoning_effort"] == "low" and body["max_tokens"] == 900 + 1024
    assert "max_completion_tokens" not in body
    assert res.model == "gemini-3.5-flash-lite" and res.content == '{"answer":"x"}'


def test_groq_429_switches_to_gemini_then_back_after_lock_expires(settings, monkeypatch):
    seen = []
    groq_limited = True

    def handler(request):
        seen.append(request.url.path)
        if request.url.path == GROQ_PATH and groq_limited:
            return httpx.Response(429, headers={"retry-after": "120"}, json={"error": {"message": "TPM"}})
        return ok()

    llm = LLMService(cloud(settings), transport=httpx.MockTransport(handler))
    res = asyncio.run(llm.chat([{"role": "user", "content": "hi"}]))
    assert seen == [GROQ_PATH, GEMINI_PATH] and res.model == "gemini-3.5-flash-lite"
    # Groq còn bị khoá: đi thẳng Gemini, không tốn thêm một lượt 429.
    seen.clear()
    asyncio.run(llm.chat([{"role": "user", "content": "hi"}]))
    assert seen == [GEMINI_PATH]
    # Hết thời gian khoá: quay về Groq (nhà cung cấp chính).
    import app.services.llm_service as ls
    real = ls.time.monotonic
    monkeypatch.setattr(ls.time, "monotonic", lambda: real() + 121)
    groq_limited = False
    seen.clear()
    res = asyncio.run(llm.chat([{"role": "user", "content": "hi"}]))
    assert seen == [GROQ_PATH] and res.model == "openai/gpt-oss-120b"


def test_short_groq_429_without_retries_left_switches_to_gemini(settings):
    """Groq 429 kèm retry-after ngắn (vài giây) khi LLM_MAX_RETRIES=0: chuyển Gemini thay vì trả lỗi ngay."""
    seen = []

    def handler(request):
        seen.append(request.url.path)
        if request.url.path == GROQ_PATH:
            return httpx.Response(429, headers={"retry-after": "2"}, json={"error": {"message": "TPM"}})
        return ok()

    llm = LLMService(cloud(settings, llm_max_retries=0, groq_fallback_models=""), transport=httpx.MockTransport(handler))
    res = asyncio.run(llm.chat([{"role": "user", "content": "hi"}]))
    assert seen == [GROQ_PATH, GEMINI_PATH] and res.model == "gemini-3.5-flash-lite"


def test_gemini_primary_429_switches_to_groq_using_retry_delay(settings):
    seen = []

    def handler(request):
        seen.append(json.loads(request.content)["model"])
        return gemini_429() if request.url.path == GEMINI_PATH else ok()

    llm = LLMService(cloud(settings, "gemini"), transport=httpx.MockTransport(handler))
    res = asyncio.run(llm.chat([{"role": "user", "content": "hi"}]))
    assert seen == ["gemini-3.5-flash-lite", "openai/gpt-oss-120b"] and res.model == "openai/gpt-oss-120b"
    seen.clear()
    asyncio.run(llm.chat([{"role": "user", "content": "hi"}]))
    assert seen == ["openai/gpt-oss-120b"]


def test_chain_includes_fallback_models_of_both_providers(settings):
    seen = []

    def handler(request):
        model = json.loads(request.content)["model"]
        seen.append(model)
        if model == "gemini-3.5-flash":
            return ok()
        return gemini_429() if request.url.path == GEMINI_PATH else \
            httpx.Response(429, headers={"retry-after": "600"}, json={"error": {"message": "TPD"}})

    s = cloud(settings, groq_fallback_models="openai/gpt-oss-20b", gemini_fallback_models="gemini-3.5-flash")
    res = asyncio.run(LLMService(s, transport=httpx.MockTransport(handler)).chat([{"role": "user", "content": "hi"}]))
    assert seen == ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "gemini-3.5-flash-lite", "gemini-3.5-flash"]
    assert res.model == "gemini-3.5-flash"


def test_failover_off_keeps_single_provider(settings):
    seen = []

    def handler(request):
        seen.append(request.url.path)
        return httpx.Response(429, headers={"retry-after": "600"}, json={"error": {"message": "TPD"}})

    llm = LLMService(cloud(settings, llm_cloud_failover=False), transport=httpx.MockTransport(handler))
    with pytest.raises(Exception) as exc:
        asyncio.run(llm.chat([{"role": "user", "content": "hi"}]))
    assert getattr(exc.value, "code", "") == "llm_rate_limited" and GEMINI_PATH not in seen


def test_missing_gemini_key_skips_failover(settings):
    seen = []

    def handler(request):
        seen.append(request.url.path)
        return httpx.Response(429, headers={"retry-after": "600"}, json={"error": {"message": "TPD"}})

    llm = LLMService(cloud(settings, gemini_api_key=SecretStr("")), transport=httpx.MockTransport(handler))
    with pytest.raises(Exception):
        asyncio.run(llm.chat([{"role": "user", "content": "hi"}]))
    assert set(seen) == {GROQ_PATH}


def test_gemini_only_without_key_is_config_error(settings):
    s = cloud(settings, "gemini", groq_api_key=SecretStr(""), gemini_api_key=SecretStr(""))
    with pytest.raises(Exception) as exc:
        asyncio.run(LLMService(s).chat([{"role": "user", "content": "hi"}]))
    assert getattr(exc.value, "code", "") == "gemini_key_missing" and not s.llm_configured


def test_streamed_call_switches_provider_and_streams_from_gemini(settings):
    seen, drafts = [], []

    def handler(request):
        seen.append(request.url.path)
        if request.url.path == GROQ_PATH:
            return httpx.Response(429, headers={"retry-after": "120"}, json={"error": {"message": "TPM"}})
        sse = "".join(f"data: {json.dumps({'choices': [{'delta': {'content': p}}]})}\n\n" for p in ('{"answer":', '"x"}'))
        return httpx.Response(200, headers={"content-type": "text/event-stream"}, content=(sse + "data: [DONE]\n\n").encode())

    llm = LLMService(cloud(settings), transport=httpx.MockTransport(handler))
    res = asyncio.run(llm.chat([{"role": "user", "content": "hi"}], on_progress=drafts.append))
    assert seen == [GROQ_PATH, GEMINI_PATH] and res.content == '{"answer":"x"}' and drafts[-1] == '{"answer":"x"}'


def test_tools_and_quick_text_fail_over_to_gemini(settings):
    seen = []

    def handler(request):
        body = json.loads(request.content)
        seen.append(body["model"])
        if request.url.path == GROQ_PATH:
            return httpx.Response(429, headers={"retry-after": "120"}, json={"error": {"message": "TPM"}})
        return httpx.Response(200, json={"choices": [{"message": {"content": "Câu hỏi viết lại", "tool_calls": []}}]})

    llm = LLMService(cloud(settings), transport=httpx.MockTransport(handler))
    res = asyncio.run(llm.chat_with_tools([{"role": "user", "content": "hi"}], [], timeout_s=5))
    assert seen == ["openai/gpt-oss-120b", "gemini-3.5-flash-lite"] and res.model == "gemini-3.5-flash-lite"
    seen.clear()
    text = asyncio.run(llm.quick_text([{"role": "user", "content": "hi"}], model="openai/gpt-oss-20b", timeout_s=5))
    assert seen == ["openai/gpt-oss-20b", "gemini-3.5-flash-lite"] and text == "Câu hỏi viết lại"


def test_gemini_503_overload_switches_to_groq_and_avoids_gemini_briefly(settings, monkeypatch):
    seen = []

    def handler(request):
        seen.append(request.url.path)
        if request.url.path == GEMINI_PATH:
            return httpx.Response(503, json=[{"error": {"code": 503, "status": "UNAVAILABLE",
                                                        "message": "The model is overloaded."}}])
        return ok()

    llm = LLMService(cloud(settings, "gemini"), transport=httpx.MockTransport(handler))
    res = asyncio.run(llm.chat([{"role": "user", "content": "hi"}]))
    # Chuyển ngay, không chờ thử lại Gemini.
    assert seen == [GEMINI_PATH, GROQ_PATH] and res.model == "openai/gpt-oss-120b"
    seen.clear()
    asyncio.run(llm.chat([{"role": "user", "content": "hi"}]))
    assert seen == [GROQ_PATH]
    # Hết LLM_OVERLOAD_COOLDOWN_S (30 s): thử lại Gemini (nhà cung cấp chính).
    import app.services.llm_service as ls
    real = ls.time.monotonic
    monkeypatch.setattr(ls.time, "monotonic", lambda: real() + 31)
    seen.clear()
    asyncio.run(llm.chat([{"role": "user", "content": "hi"}]))
    assert seen[0] == GEMINI_PATH


def test_groq_500_switches_to_gemini_in_stream_tools_and_quick_text(settings):
    seen = []

    def handler(request):
        seen.append(request.url.path)
        if request.url.path == GROQ_PATH:
            return httpx.Response(500, json={"error": {"message": "internal"}})
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"answer":"x"}', "tool_calls": []}}]})

    s = cloud(settings, llm_overload_cooldown_s=0)
    llm = LLMService(s, transport=httpx.MockTransport(handler))
    drafts = []
    res = asyncio.run(llm.chat([{"role": "user", "content": "hi"}], on_progress=drafts.append))
    assert seen == [GROQ_PATH, GEMINI_PATH] and res.content == '{"answer":"x"}' and drafts
    for call in (lambda: llm.chat_with_tools([{"role": "user", "content": "hi"}], [], timeout_s=5),
                 lambda: llm.quick_text([{"role": "user", "content": "hi"}], model="openai/gpt-oss-20b", timeout_s=5)):
        seen.clear()
        asyncio.run(call())
        assert seen == [GROQ_PATH, GEMINI_PATH]


def test_5xx_with_single_provider_keeps_retrying_same_model(settings, monkeypatch):
    import app.services.llm_service as ls

    async def no_sleep(*_a, **_k):
        return None
    monkeypatch.setattr(ls.asyncio, "sleep", no_sleep)
    seen = []

    def handler(request):
        seen.append(request.url.path)
        return httpx.Response(503, json={"error": {"message": "overloaded"}}) if len(seen) == 1 else ok()

    llm = LLMService(cloud(settings, gemini_api_key=SecretStr("")), transport=httpx.MockTransport(handler))
    res = asyncio.run(llm.chat([{"role": "user", "content": "hi"}]))
    assert seen == [GROQ_PATH, GROQ_PATH] and res.content == '{"answer":"x"}'
