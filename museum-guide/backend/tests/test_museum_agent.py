"""Agent biết danh mục bảo tàng (RAG_AGENT_MODE=first): bản đồ bảo tàng, bộ tool, khi nào gọi agent, cứu câu bị
cổng bằng chứng chặn và các trường hợp vẫn phải từ chối. Mọi lời gọi LLM đi qua httpx.MockTransport."""
from __future__ import annotations

import json

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.main import create_app
from app.services.agent_tools import TOOL_NAMES, TOOL_SPECS, AgentTools, EvidenceRegistry
from app.services.llm_service import LLMService
from app.services.rag_service import parse_agent_verdict

pytestmark = pytest.mark.integration


def tool_call(name, args, cid="call_1"):
    return httpx.Response(200, json={"choices": [{"message": {"content": "", "tool_calls": [
        {"id": cid, "type": "function", "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}]}}]})


def say(text):
    return httpx.Response(200, json={"choices": [{"message": {"content": text}}]})


def final(evidence=("S1",)):
    body = {"statements": [{"text": "Tư liệu kể lại sự kiện này.", "evidence": list(evidence)}], "used_images": []}
    return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(body, ensure_ascii=False)}}]})


class Script:
    """Lượt có `tools` là pha agent, lượt không có `tools` là pha viết."""

    def __init__(self, agent_replies, final_reply=None):
        self.agent = list(agent_replies)
        self.final = final_reply or final()
        self.calls = []

    def __call__(self, request):
        body = json.loads(request.content)
        self.calls.append(body)
        if "tools" in body:
            return self.agent.pop(0) if self.agent else say("DONE")
        return self.final

    @property
    def agent_calls(self):
        return [c for c in self.calls if "tools" in c]

    @property
    def main_calls(self):
        return [c for c in self.calls if "tools" not in c]


def make(settings, script, mode="first"):
    s = settings.model_copy(update={"llm_provider": "groq", "groq_api_key": SecretStr("fake-groq-test-key"),
                                    "rag_guide_mode": True, "rag_prompt_version": "v2", "rag_agent_mode": mode,
                                    "llm_max_retries": 0})
    return TestClient(create_app(s, llm=LLMService(s, transport=httpx.MockTransport(script))))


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


# ---- bản đồ bảo tàng

def test_catalog_lists_every_zone_topic_and_exhibit(settings):
    with make(settings, Script([])) as client:
        cat = client.app.state.catalog
        kinds = {k: [e for e in cat.entries if e.kind == k] for k in ("zone", "story", "topic", "item", "intro")}
        assert {e.key for e in kinds["zone"]} == {"bridge", "flag", "museum", "monument", "union", "donbienphong"}
        assert len(kinds["topic"]) == 4 and len(kinds["item"]) == 27 and len(kinds["story"]) == 8
        assert len(cat.by_key) == len(cat.entries)                       # khoá không trùng
        assert cat.by_key["museum/topic-2/choi-loa"].evidence > 0        # mục nối được tới đoạn tư liệu
        text = cat.manifest("vi")
        assert all(e.key in text for e in cat.entries)
        assert "NOT IN THE ARCHIVE" in text and "giá vé" in text
        assert len(text) < 7000                                          # vừa prompt, ~2.000 token


def test_catalog_match_finds_named_exhibits_in_three_languages(settings):
    with make(settings, Script([])) as client:
        cat = client.app.state.catalog

        def top(q):
            return cat.match(q, k=1)[0][0].key
        assert top("Học sinh Vĩnh Linh sơ tán theo kế hoạch K.8 như thế nào?") == "museum/topic-2/hanh-ly"
        assert top("Where can I learn about the loudspeaker contest?") == "museum/topic-2/choi-loa"
        assert top("这座桥为什么有两种颜色？") == "bridge/cau-hai-mau"
        assert cat.get("hanh-ly").key == "museum/topic-2/hanh-ly"       # mã ngắn duy nhất
        assert cat.get("choi-co") is None                                # mã ngắn trùng ở hai khu: phải dùng khoá đầy đủ


# ---- bộ tool

def test_tool_set_is_small_and_every_tool_says_when_to_use_it():
    assert TOOL_NAMES == {"get_exhibit", "search_archive", "read_passage", "get_timeline", "find_source_disagreements"}
    assert all(len(spec["function"]["description"]) > 60 for spec in TOOL_SPECS)


def test_get_exhibit_opens_any_map_entry_with_its_own_passages(settings):
    with make(settings, Script([])) as client:
        st = client.app.state
        tools = AgentTools(st.index, EvidenceRegistry(8), catalog=st.catalog, question="kế hoạch K.8 sơ tán")
        out = tools.run("get_exhibit", json.dumps({"exhibit": "museum/topic-2/hanh-ly"}))
        _, anchors = st.catalog.scope(st.catalog.by_key["museum/topic-2/hanh-ly"])
        assert out["results"] and set(tools.registry.chunk_ids) <= anchors
        assert "NOT citable" in out["orientation_note"] and "chunk_id" not in json.dumps(out)
        topic = tools.run("get_exhibit", json.dumps({"exhibit": "museum/topic-2"}))
        assert any(c["key"] == "museum/topic-2/choi-loa" for c in topic["contains"])
        wrong = tools.run("get_exhibit", json.dumps({"exhibit": "museum/topic-9/loa"}))
        assert wrong["is_error"] and "closest_keys" in wrong
        assert tools.opened == ["museum/topic-2/hanh-ly", "museum/topic-2"]


def test_search_archive_can_stay_inside_one_exhibit(settings):
    with make(settings, Script([])) as client:
        st = client.app.state
        tools = AgentTools(st.index, EvidenceRegistry(8), catalog=st.catalog)
        out = tools.run("search_archive", json.dumps({"query": "loa phát thanh", "exhibit": "museum/topic-2/choi-loa"}))
        related, anchors = st.catalog.scope(st.catalog.by_key["museum/topic-2/choi-loa"])
        assert out["results"] and set(tools.registry.chunk_ids) <= related | anchors


def test_parse_agent_verdict_keeps_only_refs_issued_by_tools():
    registry = EvidenceRegistry(8)
    for cid in ("a", "b", "c"):
        registry.add(cid)
    assert parse_agent_verdict("DONE R3 R1 R9", registry) == ("done", ["R3", "R1"])
    assert parse_agent_verdict("NOT_FOUND", registry) == ("not_found", [])
    assert parse_agent_verdict("Tôi nghĩ là xong", registry) == (None, [])


# ---- khi nào gọi agent, và agent đổi kết quả thế nào

def test_question_naming_an_exhibit_elsewhere_sends_its_passages_to_the_writer(settings):
    script = Script([tool_call("get_exhibit", {"exhibit": "museum/topic-2/hanh-ly"}), say("DONE R4 R5")])
    with make(settings, script) as client:
        body, trace = ask(client, "Học sinh Vĩnh Linh sơ tán theo kế hoạch K.8 như thế nào?", {"zone_id": "bridge"})
        st = client.app.state
        _, anchors = st.catalog.scope(st.catalog.by_key["museum/topic-2/hanh-ly"])
        anchor_texts = {st.index.chunk(cid)["content"] for cid in anchors if cid in st.index.by_id}
    agent = trace["agent"]
    assert agent["trigger"] == "catalog_miss" and agent["opened"] == ["museum/topic-2/hanh-ly"]
    assert agent["seed_refs"] == ["R1", "R2", "R3"] and agent["selected_refs"] == ["R4", "R5"]
    # Bản đồ bảo tàng và nơi khách đứng có trong prompt của agent.
    first = script.agent_calls[0]["messages"]
    assert "MUSEUM MAP" in first[0]["content"] and "museum/topic-2/hanh-ly" in first[0]["content"]
    assert "VISITOR LOCATION: bridge" in first[-1]["content"]
    # Pha viết chỉ nhận đoạn của đúng hiện vật: đoạn tìm lần đầu (lệch chủ đề, không được chọn) bị bỏ.
    assert len(script.main_calls) == 1
    passages = json.loads(trace["llm_context"])["passages"]
    assert passages and all(p["content"] in anchor_texts for p in passages)


def test_gate_refusal_is_rescued_when_the_agent_finds_the_exhibit(settings):
    script = Script([tool_call("get_exhibit", {"exhibit": "museum/topic-4/sum-hop"}), say("DONE R4")])
    with make(settings, script) as client:
        body, trace = ask(client, "Sau năm 1973 có đám cưới rước dâu qua cầu không?")
    agent = trace["agent"]
    assert agent["trigger"] == "gate_failed" and agent["gate_ok"] is False
    assert agent["rescued"] is True and agent["rescue"]
    assert script.main_calls, "câu được cứu phải đi tiếp sang pha viết"


def test_agent_not_found_keeps_the_refusal_without_calling_the_writer(settings):
    script = Script([say("NOT_FOUND")])
    with make(settings, script) as client:
        body, trace = ask(client, "Sau năm 1973 có đám cưới rước dâu qua cầu không?")
    assert body["insufficient_evidence"] and trace["reason"] == "agent_not_found"
    assert not script.main_calls


def test_off_topic_agent_evidence_does_not_rescue_a_refusal(settings):
    script = Script([tool_call("get_exhibit", {"exhibit": "flag/choi-co"}), say("DONE R4 R5")])
    with make(settings, script) as client:
        body, trace = ask(client, "Sau năm 1973 có đám cưới rước dâu qua cầu không?")
    assert trace["agent"]["rescued"] is False and body["insufficient_evidence"]
    assert trace["reason"] == "evidence_gate" and not script.main_calls


def test_simple_lookup_takes_the_fast_path_without_agent(settings):
    script = Script([])
    with make(settings, script) as client:
        _, trace = ask(client, "Phát thanh viên O Nhạn là ai?", {"zone_id": "museum", "topic_id": "topic-1"})
    assert "agent" not in trace and not script.agent_calls and len(script.main_calls) == 1


@pytest.mark.parametrize("message", ["Who designed the Eiffel Tower?", "Giá vé vào cổng hôm nay là bao nhiêu?"])
def test_out_of_archive_questions_never_call_the_agent(settings, message):
    script = Script([tool_call("search_archive", {"query": "x"})])
    with make(settings, script) as client:
        body, _ = ask(client, message, {"zone_id": "flag"})
    assert body["insufficient_evidence"] and not script.calls


def test_agent_errors_fall_back_to_the_previous_decision(settings):
    script = Script([httpx.Response(429, json={"error": {"message": "rate limit"}})])
    with make(settings, script) as client:
        body, trace = ask(client, "Sau năm 1973 có đám cưới rước dâu qua cầu không?")
    assert trace["agent"]["error"] == "llm_rate_limited"
    assert body["insufficient_evidence"] and trace["reason"] == "evidence_gate"
