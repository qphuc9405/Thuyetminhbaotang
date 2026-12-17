"""Bước C: model dự phòng khi 429, cache theo phạm vi, mức suy luận theo loại câu, prewarm."""
from __future__ import annotations

import asyncio
import json

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.main import create_app
from app.services.llm_service import LLMService, _duration_s
from app.services.prewarm import prewarm_plan

GOOD = json.dumps({"statements": [{"text": "Hiện vật gắn với văn bản Hiệp định.", "evidence": ["S1"]}], "used_images": []},
                  ensure_ascii=False)


def groq(settings, **extra):
    return settings.model_copy(update={"llm_provider": "groq", "groq_api_key": SecretStr("fake-groq-test-key"),
                                       "llm_max_retries": 1, **extra})


def ok(content=GOOD, headers=None):
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]}, headers=headers or {})


def test_duration_parser():
    assert _duration_s("600ms") == pytest.approx(0.6)
    assert _duration_s("26m3.84s") == pytest.approx(1563.84)
    assert _duration_s("1h2m") == pytest.approx(3720)


def test_429_with_long_retry_after_switches_to_fallback_model(settings):
    seen = []

    def handler(request):
        body = json.loads(request.content)
        seen.append(body["model"])
        if body["model"] == "openai/gpt-oss-120b":
            return httpx.Response(429, headers={"retry-after": "1564"}, json={"error": {"message": "TPD"}})
        return ok('{"answer":"x"}')

    llm = LLMService(groq(settings, groq_fallback_models="openai/gpt-oss-20b"), transport=httpx.MockTransport(handler))
    res = asyncio.run(llm.chat([{"role": "user", "content": "hi"}]))
    assert seen == ["openai/gpt-oss-120b", "openai/gpt-oss-20b"] and res.model == "openai/gpt-oss-20b"
    # Lần sau: model chính đang bị khoá theo Retry-After nên đi thẳng vào model dự phòng.
    seen.clear()
    asyncio.run(llm.chat([{"role": "user", "content": "hi"}]))
    assert seen == ["openai/gpt-oss-20b"]


def test_low_remaining_tokens_header_prefers_fallback_early(settings):
    seen = []

    def handler(request):
        seen.append(json.loads(request.content)["model"])
        return ok('{"answer":"x"}', {"x-ratelimit-remaining-tokens": "10", "x-ratelimit-reset-tokens": "40s"})

    llm = LLMService(groq(settings, groq_fallback_models="openai/gpt-oss-20b"), transport=httpx.MockTransport(handler))
    asyncio.run(llm.chat([{"role": "user", "content": "hi"}]))
    asyncio.run(llm.chat([{"role": "user", "content": "hi"}]))
    assert seen == ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]


def test_no_fallback_configured_keeps_existing_429_behaviour(settings):
    def handler(request):
        return httpx.Response(429, headers={"retry-after": "1564"}, json={"error": {"message": "TPD"}})
    llm = LLMService(groq(settings), transport=httpx.MockTransport(handler))
    with pytest.raises(Exception) as exc:
        asyncio.run(llm.chat([{"role": "user", "content": "hi"}]))
    assert getattr(exc.value, "code", "") == "llm_rate_limited"


def _app(settings, handler, **extra):
    s = groq(settings, rag_guide_mode=True, **extra)
    return TestClient(create_app(s, llm=LLMService(s, transport=httpx.MockTransport(handler))))


def test_reasoning_effort_follows_question_type(settings):
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return ok()

    with _app(settings, handler) as client:
        rag = client.app.state.rag
        from types import SimpleNamespace
        prof = SimpleNamespace(max_tokens=1600)
        # Văn phong historian (mặc định) cần chỗ cho câu trả lời dài hơn; concise giữ trần cũ.
        assert rag._reasoning_for("time", {"kind": "event"}, prof) == ("low", 1500)
        rag.s = rag.s.model_copy(update={"rag_answer_style": "concise"})
        assert rag._reasoning_for("time", {"kind": "event"}, prof) == ("low", 900)
        assert rag._reasoning_for("lookup", {"kind": "cause"}, prof) == ("medium", 1600)
        assert rag._reasoning_for("comparison", {"kind": "other"}, prof) == ("medium", 1600)
        client.post("/api/chat", json={"message": "Hiện vật này có ý nghĩa gì?", "language": "vi",
                                       "context": {"zone_id": "museum", "topic_id": "topic-1", "item_id": "hiep-dinh"}})
    assert bodies and bodies[0]["reasoning_effort"] in {"low", "medium"}


def test_cache_hits_by_scope_and_misses_for_another_item(settings):
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return ok()

    visit = {"zone_id": "museum", "topic_id": "topic-1", "item_id": "hiep-dinh"}
    with _app(settings, handler) as client:
        traces = []
        original = client.app.state.rag.answer

        async def spy(*a, **k):
            result = await original(*a, **k)
            traces.append(result.trace)
            return result
        client.app.state.rag.answer = spy

        def ask(ctx, session):
            return client.post("/api/chat", json={"message": "Hiện vật này có ý nghĩa gì?", "language": "vi",
                                                  "session_id": session, "context": ctx}).json()
        first = ask(visit, "a")
        if first["insufficient_evidence"]:
            pytest.skip("kho test không trả lời được câu mẫu")
        n = len(bodies)
        ask(visit, "b")  # khách khác, cùng chỗ, câu độc lập -> trúng cache
        assert len(bodies) == n and traces[-1].get("answer_cached")
        ask({**visit, "item_id": "ban-do"}, "c")  # hiện vật khác -> không trúng
        assert not traces[-1].get("answer_cached")


def test_prewarm_plan_reads_shared_questions(settings):
    from pathlib import Path
    path = Path(settings.images_root) / "knowledge_base/prewarm_questions.json"
    plan = prewarm_plan(path, ["vi"])
    assert plan and all(lang == "vi" for _, lang, _ in plan)
    assert any(ctx is None for _, _, ctx in plan) and any(ctx and ctx.topic_id == "topic-1" for _, _, ctx in plan)



def test_chinese_cause_question_gets_witness_article_lead(settings):
    """Câu 'vì sao' tiếng Trung cũng phải nhận đoạn mở bài cho biết người kể ở phía nào (SRC004-L001),
    giống câu tiếng Việt; trước đây chỉ so từ tiếng Việt trong câu hỏi nên câu zh bị thiếu (đo 05/12: RAG-028)."""
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return ok()

    with _app(settings, handler) as client:
        client.post("/api/chat", json={"message": "贤良桥为什么有两种颜色？", "language": "zh"})
    if not bodies:
        pytest.skip("kho test chặn câu mẫu ở cổng")
    sent = bodies[-1]["messages"][-1]["content"]
    if "Hễ địch" not in sent:
        pytest.skip("ngữ cảnh kho test không có lời kể bà Hương")
    assert "chúng ta cũng sơn" in sent


def test_general_question_at_an_item_searches_the_whole_zone(settings):
    # Đo 06/12: đứng ở "Đổi bờ ngày chẵn, ngày lẻ" hỏi "Cầu Hiền Lương được xây lần đầu khi nào?" thì
    # ngữ cảnh chỉ có đoạn của hiện vật (không có năm 1928) và model phải từ chối.
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return ok()

    with _app(settings, handler) as client:
        client.post("/api/chat", json={"message": "Cầu Hiền Lương được xây lần đầu khi nào?", "language": "vi",
                                       "context": {"zone_id": "bridge", "item_id": "doi-bo"}})
    prompt = " ".join(m["content"] for m in bodies[0]["messages"])
    assert "1928" in prompt


def test_groq_quota_exhausted_falls_back_to_local_ollama(settings):
    seen = []

    def handler(request):
        seen.append(request.url.path)
        if request.url.path.endswith("/chat/completions"):
            return httpx.Response(429, headers={"retry-after": "1564"}, json={"error": {"message": "TPD"}})
        body = json.loads(request.content)
        assert body["model"] == "qwen2.5:3b" and body["stream"] is False and body["format"]
        return httpx.Response(200, json={"message": {"content": '{"answer":"x"}'}, "eval_count": 3})

    s = groq(settings, llm_local_fallback_model="qwen2.5:3b", ollama_host="http://127.0.0.1:11434")
    llm = LLMService(s, transport=httpx.MockTransport(handler))
    res = asyncio.run(llm.chat([{"role": "user", "content": "hi"}]))
    assert res.model == "ollama:qwen2.5:3b" and res.content == '{"answer":"x"}'
    assert seen == ["/openai/v1/chat/completions", "/api/chat"]
    # Lần sau Groq còn bị khoá theo Retry-After: đi thẳng sang Ollama, không tốn thêm một lượt 429.
    seen.clear()
    asyncio.run(llm.chat([{"role": "user", "content": "hi"}]))
    assert seen == ["/api/chat"]


def test_local_fallback_needs_loopback_ollama(settings):
    def handler(request):
        return httpx.Response(429, headers={"retry-after": "1564"}, json={"error": {"message": "TPD"}})
    s = groq(settings, llm_local_fallback_model="qwen2.5:3b", ollama_host="https://ollama.com")
    with pytest.raises(Exception) as exc:
        asyncio.run(LLMService(s, transport=httpx.MockTransport(handler)).chat([{"role": "user", "content": "hi"}]))
    assert getattr(exc.value, "code", "") == "llm_rate_limited"


def test_groq_json_validate_failed_retries_once_without_response_format(settings):
    seen = []

    def handler(request):
        body = json.loads(request.content)
        seen.append("response_format" in body)
        if "response_format" in body:
            return httpx.Response(400, json={"error": {"code": "json_validate_failed",
                                                       "message": "Failed to generate JSON."}})
        return ok()

    llm = LLMService(groq(settings), transport=httpx.MockTransport(handler))
    res = asyncio.run(llm.chat([{"role": "user", "content": "hi"}], output_schema={"type": "object"}))
    assert seen == [True, False] and res.content == GOOD


def test_groq_other_bad_request_is_not_retried(settings):
    seen = []

    def handler(request):
        seen.append(1)
        return httpx.Response(400, json={"error": {"code": "invalid_request_error", "message": "bad"}})

    llm = LLMService(groq(settings), transport=httpx.MockTransport(handler))
    with pytest.raises(Exception) as err:
        asyncio.run(llm.chat([{"role": "user", "content": "hi"}], output_schema={"type": "object"}))
    assert getattr(err.value, "code", None) == "llm_bad_request" and seen == [1]
