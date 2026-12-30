"""Ollama Cloud làm nguồn chính: định dạng yêu cầu, tool, hết credit (402) thì chuyển nguồn."""
from __future__ import annotations

import asyncio
import json

import httpx
import pytest
from pydantic import SecretStr

from app.core.exceptions import ConfigError, LLMUnavailable
from app.services.llm_service import LLMService

HI = [{"role": "user", "content": "hi"}]


def cloud(settings, **extra):
    return settings.model_copy(update={"llm_provider": "ollama_cloud", "ollama_api_key": SecretStr("fake-ollama-key"),
                                       "groq_api_key": SecretStr(""), "gemini_api_key": SecretStr(""),
                                       "llm_gpu_host": "", "llm_max_retries": 0, **extra})


def ok(content='{"answer":"x"}', **msg):
    return httpx.Response(200, json={"choices": [{"message": {"content": content, **msg}}]})


def service(settings, handler, **extra):
    return LLMService(cloud(settings, **extra), transport=httpx.MockTransport(handler))


def test_wire_format(settings):
    seen = []

    def handler(r):
        seen.append((str(r.url), r.headers["authorization"], json.loads(r.content)))
        return ok()

    res = asyncio.run(service(settings, handler).chat(HI, max_tokens=900, reasoning_effort="low"))
    url, auth, body = seen[0]
    assert url == "https://ollama.com/v1/chat/completions" and auth == "Bearer fake-ollama-key"
    assert body["model"] == "gpt-oss:120b" and body["reasoning_effort"] == "low" and body["max_tokens"] == 900 + 1024
    assert "response_format" not in body and "max_completion_tokens" not in body
    assert "Return only valid JSON" in body["messages"][0]["content"]
    assert res.content == '{"answer":"x"}'


def test_stream_hides_reasoning_and_reads_usage(settings):
    chunks = [{"choices": [{"delta": {"reasoning": "nghĩ"}}]}, {"choices": [{"delta": {"content": '{"answer":'}}]},
              {"choices": [{"delta": {"content": '"x"}'}}]}, {"choices": [], "usage": {"prompt_tokens": 7, "completion_tokens": 3}}]
    sse = "".join(f"data: {json.dumps(c)}\n\n" for c in chunks) + "data: [DONE]\n\n"
    drafts = []
    res = asyncio.run(service(settings, lambda r: httpx.Response(
        200, text=sse, headers={"content-type": "text/event-stream"})).chat(HI, on_progress=drafts.append))
    assert res.content == '{"answer":"x"}' and drafts == ['{"answer":', '{"answer":"x"}']
    assert res.usage == {"prompt_tokens": 7, "completion_tokens": 3}


def test_bad_stream_json_retries_without_response_format(settings):
    bodies = []

    def handler(r):
        bodies.append(json.loads(r.content))
        if len(bodies) == 1:
            return httpx.Response(200, text='data: {"choices":[{"delta":{"content":"hong"}}]}\n\ndata: [DONE]\n\n',
                                  headers={"content-type": "text/event-stream"})
        return ok()

    res = asyncio.run(service(settings, handler, llm_max_retries=1).chat(HI, on_progress=lambda _: None))
    assert res.content == '{"answer":"x"}' and bodies[1]["stream"] is False
    assert "response_format" not in bodies[1] and "stream_options" not in bodies[1]


def test_tools(settings):
    call = [{"id": "1", "type": "function", "function": {"name": "search", "arguments": "{}"}}]
    res = asyncio.run(service(settings, lambda r: ok("", tool_calls=call)).chat_with_tools(HI, [{"type": "function"}]))
    assert res.message["tool_calls"] == call


@pytest.mark.parametrize("method", ["chat", "tools", "quick"])
def test_402_moves_to_groq_and_skips_ollama_next_time(settings, method):
    hosts = []

    def handler(r):
        hosts.append(r.url.host)
        return httpx.Response(402, json={"error": "no credits"}) if r.url.host == "ollama.com" else ok()

    svc = service(settings, handler, groq_api_key=SecretStr("g"), ollama_cloud_fallback_models="gpt-oss:20b")
    run = {"chat": lambda: svc.chat(HI), "tools": lambda: svc.chat_with_tools(HI, []),
           "quick": lambda: svc.quick_text(HI, model="openai/gpt-oss-20b", timeout_s=5)}[method]

    async def twice():
        await run()
        await run()
    asyncio.run(twice())
    assert hosts[0] == "ollama.com" and hosts[-1] == "api.groq.com"
    if method == "chat":
        assert hosts == ["ollama.com", "api.groq.com", "api.groq.com"]


def test_402_without_fallback_reports_credit(settings):
    with pytest.raises(LLMUnavailable) as e:
        asyncio.run(service(settings, lambda r: httpx.Response(402, json={})).chat(HI))
    assert e.value.code == "llm_quota_exceeded"


def test_missing_key_and_never_a_silent_paid_fallback(settings):
    with pytest.raises(ConfigError) as e:
        asyncio.run(service(settings, lambda r: ok(), ollama_api_key=SecretStr("")).chat(HI))
    assert e.value.code == "ollama_key_missing"
    s = cloud(settings, llm_provider="groq", groq_api_key=SecretStr("g"))
    assert s.cloud_providers() == ["groq"]
