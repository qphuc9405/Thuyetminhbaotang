"""Bước G: system prompt v2."""
from __future__ import annotations

import json

import httpx
from fastapi.testclient import TestClient

from app.main import create_app
from app.services.llm_service import LLMService
from app.services.prompts import build_system_prompt
from app.services.query_plan import prepare_question


def test_v2_keeps_historical_rules_and_language_and_length():
    text = build_system_prompt("vi", 120)
    assert "20 July 1954" in text and "21 July 1954" in text
    assert "not a national border" in text
    assert "Administrative names change over time" in text
    assert "Vietnamese" in text and "At most 120 words" in text
    assert "{" not in text.split("OUTPUT")[0]  # mọi chỗ trống đã được điền
    assert "chinese" in build_system_prompt("zh", 80).lower()


def test_v2_tools_section_only_when_tools_are_enabled():
    assert "TOOLS" not in build_system_prompt("en", 100)
    with_tools = build_system_prompt("en", 100, tools_enabled=True, max_tool_rounds=2)
    assert "TOOLS (only when tools are provided)" in with_tools and "At most 2 rounds" in with_tools


def test_v2_system_prompt_never_contains_the_visitor_question(settings):
    seen = []
    question = "Hiện vật này có ý nghĩa gì?"

    def handler(request):
        seen.append(json.loads(request.content))
        return httpx.Response(200, json={"message": {"content": json.dumps({"statements": [], "used_images": []})}})

    s = settings.model_copy(update={"rag_guide_mode": True, "rag_prompt_version": "v2"})
    app = create_app(s, llm=LLMService(s, transport=httpx.MockTransport(handler)))
    with TestClient(app) as client:
        client.post("/api/chat", json={"message": question, "language": "vi",
                                       "context": {"zone_id": "museum", "topic_id": "topic-1", "item_id": "hiep-dinh"}})
    assert seen, "câu hỏi phải tới được model"
    system = seen[-1]["messages"][0]["content"]
    assert system.startswith("ROLE") and question not in system and "TOOLS" not in system
    assert "TRUSTED ANSWER REQUIREMENTS FOR THIS TURN" in system
    assert question in seen[-1]["messages"][-1]["content"]


def test_v2_welcome_note_follows_plan():
    plan = prepare_question("Xin chào, giới thiệu giúp tôi về di tích")
    if getattr(plan, "welcome", False):
        assert "welcoming introduction" in build_system_prompt("vi", 100, plan)


def test_witness_pronoun_rule_is_in_v2_prompt():
    from app.services.prompts import WITNESS_PRONOUNS, build_system_prompt
    text = build_system_prompt("vi", 120)
    assert WITNESS_PRONOUNS in text and "{witness_pronouns}" not in text



def test_prompts_forbid_markdown_and_keep_successive_structures_apart():
    from app.services import rag_service
    from app.services.prompts import PLAIN_PROSE, STRUCTURE_HISTORY
    v2 = build_system_prompt("vi", 120)
    assert PLAIN_PROSE in v2 and STRUCTURE_HISTORY in v2
    assert "{plain_prose}" in rag_service.SYSTEM_PROMPT and "{structure_history}" in rag_service.SYSTEM_PROMPT
    assert "{plain_prose}" in rag_service.LOCAL_SYSTEM_PROMPT
    assert "**bold**" not in rag_service.SYSTEM_PROMPT.replace(PLAIN_PROSE, "")
    assert "hiện nay" in STRUCTURE_HISTORY and "first built" in STRUCTURE_HISTORY


def test_historian_style_widens_cloud_answers_only(settings):
    from app.services.prompts import HISTORIAN_STYLE
    from app.services.rag_service import RagService
    assert "overrides any earlier instruction" in HISTORIAN_STYLE and "sources disagree" in HISTORIAN_STYLE
    assert "trace the later structures in order" in build_system_prompt("vi", 120)
    cloud = settings.model_copy(update={"rag_guide_mode": True, "llm_provider": "groq", "rag_answer_style": "historian"})
    service = RagService.__new__(RagService)
    service.s = cloud
    assert service._historian(fast=False) and not service._historian(fast=True)
    service.s = cloud.model_copy(update={"rag_answer_style": "concise"})
    assert not service._historian(fast=False)


def test_historian_style_reaches_the_cloud_model_prompt(settings):
    from app.services.prompts import HISTORIAN_STYLE, PLAIN_PROSE
    seen = []

    def handler(request):
        seen.append(json.loads(request.content))
        return httpx.Response(200, json={"message": {"content": json.dumps({"statements": [], "used_images": []})}})

    s = settings.model_copy(update={"rag_guide_mode": True, "ollama_model": "gpt-oss:120b-cloud"})
    app = create_app(s, llm=LLMService(s, transport=httpx.MockTransport(handler)))
    with TestClient(app) as client:
        client.post("/api/chat", json={"message": "Cầu Hiền Lương được xây lần đầu khi nào?", "language": "vi"})
    assert seen, "câu hỏi phải tới được model"
    system = seen[-1]["messages"][0]["content"]
    assert HISTORIAN_STYLE in system and PLAIN_PROSE in system
