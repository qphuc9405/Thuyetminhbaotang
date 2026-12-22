"""Bước hiểu câu hỏi bằng LLM (MUSEUM_ROUTER=on) với Ollama cục bộ giả lập: câu diễn đạt khác, câu cần suy luận,
đầu ra hỏng, mã mục bịa, quá giờ, và câu lịch sử không bao giờ bị trả lời bằng danh mục."""
from __future__ import annotations

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.services.llm_service import LLMService
from app.services.museum_intent import ROUTER_KINDS, parse_router, router_schema, router_should_run

pytestmark = pytest.mark.integration


class Ollama:
    """Ollama /api/chat giả: lượt có prompt bước hiểu câu hỏi trả `route`; lượt khác (pha viết) trả lỗi 500."""

    def __init__(self, route):
        self.route = route
        self.router_calls = []
        self.other_calls = []

    def __call__(self, request):
        body = json.loads(request.content)
        if request.url.path.endswith("/api/tags"):
            return httpx.Response(200, json={"models": [{"name": "qwen3:4b-instruct-2507-q4_K_M"}]})
        messages = body.get("messages", [])
        if messages and messages[0]["content"].startswith("You route visitor questions"):
            self.router_calls.append(body)
            value = self.route(messages[-1]["content"]) if callable(self.route) else self.route
            if isinstance(value, httpx.Response):
                return value
            content = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
            return httpx.Response(200, json={"message": {"content": content}})
        self.other_calls.append(body)
        return httpx.Response(500, json={"error": "writer not simulated"})


def client_for(settings, route, **extra):
    s = settings.model_copy(update={"llm_provider": "ollama", "ollama_host": "http://127.0.0.1:11434",
                                    "ollama_model": "qwen3:4b-instruct-2507-q4_K_M", "rag_guide_mode": True,
                                    "rag_prompt_version": "v2", "rag_agent_mode": "off", "museum_router": "on",
                                    "llm_max_retries": 0, **extra})
    fake = Ollama(route)
    client = TestClient(create_app(s, llm=LLMService(s, transport=httpx.MockTransport(fake))))
    client.fake = fake
    return client


def ask(client, message, context=None, language="vi"):
    rag, traces = client.app.state.rag, []
    original = rag.answer

    async def spy(*a, **k):
        result = await original(*a, **k)
        traces.append(result.trace)
        return result
    rag.answer = spy
    body = client.post("/api/chat", json={"message": message, "language": language,
                                          **({"context": context} if context else {})}).json()
    return body, traces[-1]


def test_paraphrased_question_is_understood_by_the_llm(settings):
    with client_for(settings, {"intent": "find", "container": "", "entries": ["museum/topic-2/dia-dao"]}) as client:
        body, trace = ask(client, "Dẫn tôi tới hiện vật địa đạo")
        fake = client.fake
    assert body["mode"] == "catalog" and body["navigation"][0]["href"] == "#museum/topic-2/dia-dao"
    assert len(fake.router_calls) == 1 and not fake.other_calls, "1 lần gọi model nhỏ, không có pha viết"
    assert trace["museum_router"]["kind"] == "locate"


def test_router_schema_only_allows_real_catalog_keys(settings):
    with client_for(settings, {"intent": "find", "container": "", "entries": ["museum/topic-2/choi-loa"]}) as client:
        ask(client, "Cái loa 500W để ở đâu vậy?")
        call = client.fake.router_calls[0]
        cat = client.app.state.catalog
    schema = call["format"]                                   # Ollama: ràng buộc đầu ra bằng JSON schema
    allowed = set(schema["properties"]["entries"]["items"]["enum"])
    assert allowed == {e.key for e in cat.entries if e.kind in ("story", "item", "intro")}
    assert set(schema["properties"]["intent"]["enum"]) == set(ROUTER_KINDS)
    assert call["options"]["temperature"] == 0 and call.get("think") is False
    # Bản đồ có mô tả một dòng để model suy luận, và khách đang đứng ở đâu.
    assert "museum/topic-2/hanh-ly" in call["messages"][0]["content"] and "VISITOR IS AT" in call["messages"][-1]["content"]


def test_interest_question_gets_recommendations(settings):
    route = {"intent": "recommend", "container": "",
             "entries": ["flag/me-diem", "museum/topic-2/me-va-co", "museum/topic-4/hoang-thi-cham"]}
    with client_for(settings, route) as client:
        body, _ = ask(client, "Mình thích nghe chuyện về phụ nữ thời chiến, nên xem gì?")
    assert body["mode"] == "catalog" and body["answer"].startswith("Gợi ý cho bạn")
    assert [n["key"] for n in body["navigation"]] == route["entries"]


def test_inventory_with_paraphrased_container(settings):
    with client_for(settings, {"intent": "inventory", "container": "museum/topic-2", "entries": []}) as client:
        body, _ = ask(client, "Chủ đề thứ hai gồm những gì?")
    assert len(body["navigation"]) == 10 and "museum/topic-2/hanh-ly" in [n["key"] for n in body["navigation"]]


@pytest.mark.parametrize("bad", [
    "xin lỗi, tôi không hiểu",                                                         # không phải JSON
    {"intent": "find", "container": "", "entries": ["museum/topic-9/khong-co"]},       # mã bịa
    {"intent": "teleport", "container": "", "entries": []},                             # loại lạ
    httpx.Response(500, json={"error": "ollama down"}),                                  # Ollama lỗi
])
def test_bad_router_output_falls_back_to_the_rules(settings, bad):
    with client_for(settings, bad) as client:
        ok, _ = ask(client, "Muốn xem chuyện chọi loa thì đi đến khu nào?")      # luật nhận ra câu này
        miss, _ = ask(client, "Dẫn tôi tới hiện vật địa đạo")                   # luật không nhận ra
    assert ok["mode"] == "catalog" and ok["navigation"][0]["href"] == "#museum/topic-2/choi-loa"
    assert miss["mode"] != "catalog"


def test_router_timeout_falls_back(settings):
    def slow(_):
        raise httpx.ReadTimeout("slow")
    with client_for(settings, slow, museum_router_timeout_s=1.0) as client:
        body, trace = ask(client, "Muốn xem chuyện chọi loa thì đi đến khu nào?")
    assert body["mode"] == "catalog" and trace["museum_router"]["ok"] is False


def test_fact_questions_never_reach_the_router_or_the_catalog(settings):
    with client_for(settings, {"intent": "find", "container": "", "entries": ["flag/choi-co"]}) as client:
        for q in ["Cột cờ năm 1962 cao bao nhiêu?", "Vì sao cầu có hai màu sơn?", "Ai là người đọc loa nổi tiếng nhất?"]:
            body, _ = ask(client, q)
            assert body["mode"] != "catalog"
        assert client.fake.router_calls == []


def test_llm_history_verdict_keeps_the_history_route_with_buttons(settings):
    with client_for(settings, {"intent": "history", "container": "", "entries": ["museum/topic-2/choi-loa"]}) as client:
        body, trace = ask(client, "Loa ngày xưa đặt ở đâu dọc bờ sông?")
    assert body["mode"] != "catalog" and trace["museum_router"]["kind"] == "history"


def test_code_guard_overrides_llm_on_fact_questions():
    """LLM nói "find" cho câu hỏi số liệu/nguyên nhân: code vẫn đưa về luồng tư liệu, mục LLM chọn chỉ làm nút."""
    from app.services.museum_catalog import MuseumCatalog

    class Cat(MuseumCatalog):
        def __init__(self):
            pass
    cat = Cat()
    cat.entries, cat.by_key = [], {}
    raw = json.dumps({"intent": "find", "container": "", "entries": []})
    assert parse_router(raw, cat, "Theo hồ sơ, cột cờ cao bao nhiêu mét?").kind == "history"


def test_router_runs_only_for_visit_questions():
    assert router_should_run("Dẫn tôi tới hiện vật địa đạo")
    assert router_should_run("Đi theo thứ tự nào thì hợp lý?")
    assert router_should_run("I like stories about brave women, any suggestions?")
    assert not router_should_run("Cột cờ năm 1962 cao bao nhiêu?")
    assert not router_should_run("Thời giới tuyến, nửa cầu phía Bắc được sơn màu gì?")


def test_schema_has_no_free_text_fields(settings):
    with client_for(settings, {"intent": "overview", "container": "", "entries": []}) as client:
        schema = router_schema(client.app.state.catalog)
    assert set(schema["properties"]) == {"subject", "intent", "container", "entries"}
    assert schema["additionalProperties"] is False and list(schema["properties"])[0] == "subject"


def test_general_question_with_stray_entries_becomes_overview_or_route(settings):
    """Model 4B hay nhét mục vào câu hỏi chung chung; subject trống -> tổng quan, có nhắc thời gian -> lộ trình."""
    stray = {"subject": "", "intent": "recommend", "container": "",
             "entries": ["museum/topic-1/hiep-dinh", "museum/topic-2/choi-co"]}
    with client_for(settings, stray) as client:
        overview, _ = ask(client, "ở đây có gì hay để xem không")
        route, _ = ask(client, "Tôi chỉ có 15 phút, nên xem gì?")
    assert overview["mode"] == "catalog" and len(overview["navigation"]) == 6
    assert route["mode"] == "catalog" and route["navigation"][0]["href"] == "#bridge"


def test_past_place_question_stays_history_even_if_llm_says_find(settings):
    wrong = {"subject": "loa", "intent": "find", "container": "", "entries": ["museum/topic-2/choi-loa"]}
    with client_for(settings, wrong) as client:
        body, _ = ask(client, "Loa ngày xưa đặt ở đâu dọc bờ sông?")
    assert body["mode"] != "catalog"


def test_code_hints_are_given_to_the_model(settings):
    with client_for(settings, {"subject": "cầu hai màu", "intent": "find", "container": "",
                               "entries": ["bridge/cau-hai-mau"]}) as client:
        ask(client, "mở giúp mình phần cây cầu hai màu")
        user = client.fake.router_calls[0]["messages"][-1]["content"]
    assert "CODE HINTS" in user and "bridge/cau-hai-mau" in user.split("QUESTION")[0]
