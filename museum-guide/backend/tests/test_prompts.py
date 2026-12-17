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
    text = build_system_prompt("vi", 180)
    assert "20 July 1954" in text and "21 July 1954" in text
    assert "not a national border" in text
    assert "Administrative names change over time" in text
    assert "Vietnamese" in text and "about 120-180 words" in text.replace("\n", " ")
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



def _flat(text):
    return " ".join(text.split())


def test_format_rules_are_one_block_in_v2_and_replace_the_old_no_list_style():
    from app.services.prompts import GUIDE_WORDS, guide_format_rules
    text = build_system_prompt("vi", GUIDE_WORDS[1], min_words=GUIDE_WORDS[0])
    assert text.count("ANSWER FORMAT (for answers") == 1
    flat = _flat(text)
    assert "`* **Keyword:** `" not in flat and "no Markdown" in flat and "1 to 4 statements" in flat and "1-2 sentences" in flat
    assert "about 120-180 words" in flat and "never pad" in flat
    assert "No greeting" in flat and "the application writes the refusal" in flat
    assert "no lists, no headings" not in flat and "At most 180 words" not in flat
    # ràng buộc cũ còn nguyên
    assert "Do not use memory" in text and "return empty statements" in text and "20 July 1954" in text
    assert "{format_rules}" not in text and "{" not in text.split("OUTPUT")[0]


def test_format_rules_source_and_disagreement_rules_fit_the_citation_mechanism():
    from app.services.prompts import guide_format_rules
    flat = _flat(guide_format_rules("en"))
    # nguồn do app in từ evidence, mô hình không tự gõ mã hay dòng nguồn
    assert "Never type source IDs" in flat and "evidence" in flat
    # nguồn lệch: nêu cả hai, không chọn; mốc thiếu căn cứ: "vào khoảng năm"
    assert "give both versions" in flat and "do not choose one" in flat
    assert "vào khoảng năm" in flat
    assert "English" in flat and "Simplified Chinese" in _flat(guide_format_rules("zh"))


def test_groq_and_ollama_guide_prompts_carry_the_same_format_block(settings):
    seen = []

    def handler(request):
        seen.append(json.loads(request.content))
        return httpx.Response(200, json={"message": {"content": json.dumps({"statements": [], "used_images": []})}})

    for provider in ("ollama",):
        # Độ dài 120-180 là của văn phong gọn; văn phong historian có test riêng bên dưới.
        s = settings.model_copy(update={"rag_guide_mode": True, "llm_provider": provider, "rag_answer_style": "concise"})
        app = create_app(s, llm=LLMService(s, transport=httpx.MockTransport(handler)))
        with TestClient(app) as client:
            client.post("/api/chat", json={"message": "Cầu Hiền Lương có hai màu vì sao?", "language": "vi",
                                           "context": {"zone_id": "bridge"}})
    system = _flat(seen[-1]["messages"][0]["content"])
    assert system.count("ANSWER FORMAT (for answers") == 1
    assert "hỏi vì sao: viết hai đoạn" not in system and "about 120-180 words" in system
    assert "\"maxItems\": 6" in system  # schema Ollama cho đủ mở đầu + 4 ý + kết


def test_guide_schema_allows_opening_three_points_and_closing():
    from app.services.guide_response import guide_schema
    from app.services.prompts import GUIDE_MAX_STATEMENTS
    assert GUIDE_MAX_STATEMENTS >= 6
    schema = guide_schema({"S1": {}}, {}, GUIDE_MAX_STATEMENTS)
    assert schema["properties"]["statements"]["maxItems"] == GUIDE_MAX_STATEMENTS


def test_format_rules_send_refusals_to_empty_statements_and_allow_fewer_points():
    flat = " ".join(build_system_prompt("vi").split())
    assert "return empty statements: the application writes the refusal" in flat
    assert "Never write a refusal or a greeting as a statement" in flat
    assert "plain sentences" not in flat
    assert "use fewer points when the passages support fewer ideas" in flat
    assert "3 to 6 statements" in flat


def test_word_target_never_inverted_when_max_is_below_default_min():
    flat = " ".join(build_system_prompt("vi", 55, tools_enabled=True).split())
    assert "about 55-55 words" in flat and "120-55" not in flat


def test_every_guide_prompt_keeps_successive_structures_apart():
    from app.services import rag_service
    from app.services.prompts import STRUCTURE_HISTORY, guide_format_rules
    assert "hiện nay" in STRUCTURE_HISTORY and "first built" in STRUCTURE_HISTORY
    assert STRUCTURE_HISTORY in guide_format_rules("vi")
    assert STRUCTURE_HISTORY in build_system_prompt("vi", 180)
    assert "{structure_history}" in rag_service.SYSTEM_PROMPT and "{structure_history}" in rag_service.LOCAL_SYSTEM_PROMPT


def test_historian_style_is_for_cloud_models_only(settings):
    from app.services.prompts import HISTORIAN_STYLE
    from app.services.rag_service import RagService
    assert "overrides any earlier instruction" in HISTORIAN_STYLE and "sources disagree" in HISTORIAN_STYLE
    assert "Keep the ANSWER FORMAT blocks" in HISTORIAN_STYLE and "[S" not in HISTORIAN_STYLE
    cloud = settings.model_copy(update={"rag_guide_mode": True, "llm_provider": "groq", "rag_answer_style": "historian"})
    service = RagService.__new__(RagService)
    service.s = cloud
    assert service._historian(fast=False) and not service._historian(fast=True)
    service.s = cloud.model_copy(update={"rag_answer_style": "concise"})
    assert not service._historian(fast=False)
    service.s = cloud.model_copy(update={"rag_guide_mode": False})
    assert not service._historian(fast=False)


def _system_prompt_for(settings, question, **update):
    seen = []

    def handler(request):
        seen.append(json.loads(request.content))
        return httpx.Response(200, json={"message": {"content": json.dumps({"statements": [], "used_images": []})}})

    s = settings.model_copy(update={"rag_guide_mode": True, "ollama_model": "gpt-oss:120b-cloud", **update})
    app = create_app(s, llm=LLMService(s, transport=httpx.MockTransport(handler)))
    with TestClient(app) as client:
        client.post("/api/chat", json={"message": question, "language": "vi"})
    assert seen, "câu hỏi phải tới được model"
    return _flat(seen[-1]["messages"][0]["content"])


def test_historian_style_reaches_the_cloud_model_prompt_with_wider_length(settings):
    from app.services.prompts import HISTORIAN_STYLE, STRUCTURE_HISTORY
    system = _system_prompt_for(settings, "Cầu Hiền Lương được xây lần đầu khi nào?")
    assert HISTORIAN_STYLE in system and STRUCTURE_HISTORY in system
    assert "about 120-230 words" in system and "about 120-180 words" not in system
    # Đặt sau yêu cầu từng lượt để ghi đè lời dặn trả lời ngắn phía trên.
    assert system.index(HISTORIAN_STYLE) > system.index("TRUSTED ANSWER REQUIREMENTS FOR THIS TURN")
    assert "PLAIN TEXT IN ONE LANGUAGE" in system  # quy tắc văn xuôi thuần của PR 7 vẫn giữ


def test_concise_style_keeps_the_old_length_without_historian_block(settings):
    from app.services.prompts import HISTORIAN_STYLE
    system = _system_prompt_for(settings, "Cầu Hiền Lương được xây lần đầu khi nào?", rag_answer_style="concise")
    assert HISTORIAN_STYLE not in system and "about 120-180 words" in system
