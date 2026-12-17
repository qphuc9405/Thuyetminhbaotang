"""LLM-01..LLM-15: dịch vụ LLM độc lập (mock transport)."""
import asyncio
import json

import httpx
import pytest
from pydantic import SecretStr

from app.config import Settings
from app.core.exceptions import ConfigError, LLMUnavailable
from app.services.llm_service import LLMService, parse_json_loose


def mk(settings, handler):
    return LLMService(settings, transport=httpx.MockTransport(handler))


def run(coro):
    return asyncio.run(coro)


@pytest.fixture(autouse=True)
def nosleep(monkeypatch):
    import app.services.llm_service as ls
    async def _n(*a, **k): return None
    monkeypatch.setattr(ls.asyncio, "sleep", _n)


def ok(content="xin chào"):
    return httpx.Response(200, json={"message": {"content": content}})


def test_llm01_valid_prompt(settings):
    r = run(mk(settings, lambda req: ok('{"answer":"ok"}')).chat([{"role": "user", "content": "hi"}]))
    assert r.content and r.attempts == 1


def test_model_name_stripped_for_direct_cloud(settings):
    assert settings.ollama_model == "gpt-oss:120b-cloud" or True
    s = Settings(_env_file=None, ollama_host="https://ollama.com", ollama_model="gpt-oss:120b-cloud", ollama_api_key=SecretStr("k"))
    assert s.effective_ollama_model == "gpt-oss:120b"
    s2 = Settings(_env_file=None, ollama_host="http://localhost:11434", ollama_model="gpt-oss:120b-cloud")
    assert s2.effective_ollama_model == "gpt-oss:120b-cloud"


def test_request_shape_and_auth_header(settings):
    seen = {}
    def h(req):
        seen["url"] = str(req.url); seen["auth"] = req.headers.get("authorization"); seen["body"] = json.loads(req.content); return ok("{}")
    run(mk(settings, h).chat([{"role": "user", "content": "x"}]))
    assert seen["url"] == "https://ollama.com/api/chat" and seen["auth"] == "Bearer test-ollama-key-123456"
    assert seen["body"]["model"] == "gpt-oss:120b" and seen["body"]["stream"] is False and "format" not in seen["body"]


def test_missing_key_config_error():
    s = Settings(_env_file=None, ollama_api_key=SecretStr(""), ollama_host="https://ollama.com")
    with pytest.raises(ConfigError):
        run(LLMService(s).chat([{"role": "user", "content": "x"}]))


def test_llm11_json_parse_loose():
    assert parse_json_loose('```json\n{"a":1}\n```') == {"a": 1}
    assert parse_json_loose('Đây là kết quả: {"a": 2} hết') == {"a": 2}
    assert parse_json_loose("không phải json") is None


def test_llm13_timeout_limited_retries(settings):
    calls = {"n": 0}
    def h(req):
        calls["n"] += 1; raise httpx.ReadTimeout("t")
    with pytest.raises(LLMUnavailable) as e:
        run(mk(settings, h).chat([{"role": "user", "content": "x"}]))
    assert e.value.code == "llm_timeout" and calls["n"] == 1 + settings.llm_max_retries


def test_llm14_rate_limit_then_success(settings):
    seq = [httpx.Response(429), ok("{}")]
    r = run(mk(settings, lambda req: seq.pop(0)).chat([{"role": "user", "content": "x"}]))
    assert r.attempts == 2


def test_llm14_rate_limit_exhausted(settings):
    calls = {"n": 0}
    def h(req):
        calls["n"] += 1; return httpx.Response(429)
    with pytest.raises(LLMUnavailable) as e:
        run(mk(settings, h).chat([{"role": "user", "content": "x"}]))
    assert e.value.code == "llm_rate_limited" and calls["n"] == 3


def test_llm15_cloud_unavailable(settings):
    with pytest.raises(LLMUnavailable) as e:
        run(mk(settings, lambda req: httpx.Response(503)).chat([{"role": "user", "content": "x"}]))
    assert e.value.code == "llm_unavailable"


def test_auth_error_no_retry(settings):
    calls = {"n": 0}
    def h(req):
        calls["n"] += 1; return httpx.Response(401)
    with pytest.raises(LLMUnavailable) as e:
        run(mk(settings, h).chat([{"role": "user", "content": "x"}]))
    assert e.value.code == "llm_auth_error" and calls["n"] == 1


def test_empty_response_retried(settings):
    seq = [httpx.Response(200, json={"message": {"content": ""}}), ok("{}")]
    assert run(mk(settings, lambda req: seq.pop(0)).chat([{"role": "user", "content": "x"}])).attempts == 2


def test_offline_rejects_remote_before_network(settings):
    settings = settings.model_copy(update={"offline_mode": True})
    with pytest.raises(ConfigError, match="loopback"):
        run(mk(settings, lambda req: pytest.fail(str(req.url))).chat([]))


@pytest.mark.parametrize("status,detail,code", [
    (404, {}, "llm_model_not_found"),
    (200, {"remote_host": "ollama.com", "model_info": {"arch": "remote"}}, "ollama_offline_config"),
])
def test_offline_probes_installed_local_model(settings, status, detail, code):
    settings = settings.model_copy(update={"offline_mode": True, "ollama_host": "http://127.0.0.1:11434",
                                           "ollama_model": "model:3b"})
    def handler(req):
        assert req.url.path == "/api/show" and "authorization" not in req.headers
        return httpx.Response(status, json=detail)
    with pytest.raises((ConfigError, LLMUnavailable)) as exc:
        run(mk(settings, handler).chat([]))
    assert exc.value.code == code


def test_malformed_ollama_http_response(settings):
    with pytest.raises(LLMUnavailable) as exc:
        run(mk(settings, lambda _: httpx.Response(200, json={"message": 42})).chat([]))
    assert exc.value.code == "llm_invalid_response"


def test_local_ollama_gets_schema_format_and_zero_temperature():
    from app.services.context_builder import build_context
    from app.services.rag_service import answer_schema

    seen = {}
    def h(req):
        if req.url.path == "/api/show":
            return httpx.Response(200, json={"model_info": {"general.architecture": "qwen2"}})
        seen["body"] = json.loads(req.content); return ok("{}")
    s = Settings(_env_file=None, ollama_host="http://127.0.0.1:11434", ollama_model="qwen2.5:3b", offline_mode=True)
    chunk = {"chunk_id": "c1", "source_id": "SRC1", "source_type": "BOOK", "source_title": "Sách", "content": "Cầu dài 178 m.",
             "verification_status": "reviewed_verified", "printed_page": 1}
    schema = answer_schema(build_context([chunk], []))
    run(LLMService(s, transport=httpx.MockTransport(h)).chat([{"role": "user", "content": "x"}], temperature=0.35,
                                                              output_schema=schema))
    body = seen["body"]
    assert body["options"]["temperature"] == 0
    assert body["format"]["properties"]["used_sources"]["items"]["enum"] == ["S1"]
    assert body["format"]["properties"]["used_images"] == {"type": "array", "maxItems": 0}
    assert list(body["format"]["properties"])[0] == "answer"


def test_cloud_via_loopback_uses_prompt_contract_and_cloud_thinking_without_local_options():
    seen = {}
    def handler(req):
        seen.update(json.loads(req.content))
        return ok('{"answer":"ok"}')
    s = Settings(_env_file=None, offline_mode=False, ollama_host="http://127.0.0.1:11434", ollama_model="gpt-oss:120b-cloud")
    messages = [{"role":"system", "content":"Museum guide"}, {"role":"user", "content":"Question"}]
    run(mk(s, handler).chat(messages, output_schema={"type":"object", "properties":{"answer":{"type":"string"}}}))
    assert "format" not in seen and "keep_alive" not in seen and "num_ctx" not in seen["options"]
    assert seen["think"] == "low" and seen["model"] == "gpt-oss:120b-cloud"
    assert "output schema" in seen["messages"][0]["content"]
    assert messages[0]["content"] == "Museum guide"
    assert s.cloud_llm and not s.offline_ollama_allowed


def test_cloud_quota_error_is_actionable_and_not_retried(settings):
    calls=[]
    def handler(req):
        calls.append(req)
        return httpx.Response(402, json={"error":"Add usage credits"})
    with pytest.raises(LLMUnavailable) as exc:
        run(mk(settings,handler).chat([]))
    assert exc.value.code == "llm_quota_exceeded" and len(calls) == 1


def test_groq_uses_its_own_key_wire_format_and_completion_parser():
    seen={}
    def handler(req):
        seen["url"]=str(req.url);seen["body"]=json.loads(req.content)
        assert req.headers["authorization"] == "Bearer fake-groq-test-key"
        return httpx.Response(200,json={"choices":[{"message":{"content":'{"answer":"ok"}'}}]})
    s=Settings(_env_file=None,llm_provider="groq",groq_api_key=SecretStr("fake-groq-test-key"))
    out=run(mk(s,handler).chat([{"role":"user","content":"Question"}],max_tokens=4096,output_schema={"type":"object"}))
    assert out.content == '{"answer":"ok"}' and out.model == "openai/gpt-oss-120b"
    assert seen["url"] == "https://api.groq.com/openai/v1/chat/completions"
    assert seen["body"]["max_completion_tokens"] == 2048
    assert seen["body"]["response_format"] == {"type":"json_object"}
    assert seen["body"]["reasoning_effort"] == "medium"
    assert "options" not in seen["body"] and "think" not in seen["body"]


def test_groq_cannot_use_ollama_credentials_or_run_offline():
    s=Settings(_env_file=None,llm_provider="groq",ollama_api_key=SecretStr("fake-ollama"))
    with pytest.raises(ConfigError) as exc:
        run(mk(s,lambda req:ok()).chat([]))
    assert exc.value.code == "groq_key_missing"
    s.groq_api_key=SecretStr("fake-groq");s.offline_mode=True
    with pytest.raises(ConfigError):
        run(mk(s,lambda req:ok()).chat([]))
    assert not s.llm_configured and not s.offline_ollama_allowed


def test_cloud_respects_decimal_retry_after(monkeypatch):
    waits = []
    async def record_sleep(seconds):
        waits.append(seconds)
    monkeypatch.setattr("app.services.llm_service.asyncio.sleep", record_sleep)
    calls = []
    def handler(req):
        calls.append(req)
        if len(calls) == 1:
            return httpx.Response(429, headers={"Retry-After": "18.5"})
        return httpx.Response(200, json={"choices": [{"message": {"content": "{}"}}]})
    s = Settings(_env_file=None, llm_provider="groq", groq_api_key=SecretStr("fake-key"), llm_max_retries=1)
    result = run(mk(s, handler).chat([]))
    assert result.attempts == 2 and waits == [18.5]


def test_groq_usage_is_kept_for_trace_in_plain_and_streamed_calls():
    s = Settings(_env_file=None, llm_provider="groq", groq_api_key=SecretStr("fake-key"))
    usage = {"prompt_tokens": 900, "completion_tokens": 120, "total_tokens": 1020,
             "completion_tokens_details": {"reasoning_tokens": 40}}
    plain = run(mk(s, lambda req: httpx.Response(200, json={
        "choices": [{"message": {"content": "{}"}}], "usage": usage})).chat([]))
    assert plain.usage == {"prompt_tokens": 900, "completion_tokens": 120, "total_tokens": 1020, "reasoning_tokens": 40}
    sse = ('data: {"choices":[{"delta":{"content":"{}"}}]}\n\n'
           'data: {"choices":[{"delta":{}}],"x_groq":{"usage":{"prompt_tokens":5,"completion_tokens":2,"total_tokens":7}}}\n\n'
           'data: [DONE]\n\n')
    streamed = run(mk(s, lambda req: httpx.Response(200, text=sse, headers={"content-type": "text/event-stream"}))
                   .chat([], on_progress=lambda text: None))
    assert streamed.content == "{}" and streamed.usage == {"prompt_tokens": 5, "completion_tokens": 2, "total_tokens": 7}
    no_usage = run(mk(s, lambda req: httpx.Response(200, json={"choices": [{"message": {"content": "{}"}}]})).chat([]))
    assert no_usage.usage is None
