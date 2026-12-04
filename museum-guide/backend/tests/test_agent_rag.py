"""Bước H: agentic RAG hai pha (pha 1 gọi tool cục bộ, pha 2 là pipeline hiện có)."""
from __future__ import annotations

import json

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.main import create_app
from app.services.agent_tools import AgentTools, EvidenceRegistry
from app.services.llm_service import LLMService

VISIT = {"zone_id": "museum", "topic_id": "topic-1", "item_id": "hiep-dinh"}
QUESTION = "Hiện vật này có ý nghĩa gì?"


def tool_call(name, args, cid="call_1"):
    return httpx.Response(200, json={"choices": [{"message": {"content": "", "tool_calls": [
        {"id": cid, "type": "function", "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}]}}]})


def done():
    return httpx.Response(200, json={"choices": [{"message": {"content": "DONE"}}]})


def final(evidence=("S1",)):
    body = {"statements": [{"text": "Hiện vật gắn với văn bản Hiệp định về giới tuyến quân sự tạm thời.",
                            "evidence": list(evidence)}], "used_images": []}
    return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(body, ensure_ascii=False)}}]})


class Script:
    def __init__(self, agent_replies, final_reply=None):
        self.agent = list(agent_replies)
        self.final = final_reply or final()
        self.calls = []

    def __call__(self, request):
        body = json.loads(request.content)
        self.calls.append(body)
        if "tools" in body:
            item = self.agent.pop(0) if self.agent else done()
            return item(request) if callable(item) else item
        return self.final

    @property
    def agent_calls(self):
        return [c for c in self.calls if "tools" in c]

    @property
    def main_calls(self):
        return [c for c in self.calls if "tools" not in c]


def make(settings, script, mode="always"):
    s = settings.model_copy(update={"llm_provider": "groq", "groq_api_key": SecretStr("fake-groq-test-key"),
                                    "rag_guide_mode": True, "rag_prompt_version": "v2", "rag_agent_mode": mode,
                                    "llm_max_retries": 0})
    app = create_app(s, llm=LLMService(s, transport=httpx.MockTransport(script)))
    return TestClient(app)


def ask(client, message=QUESTION, context=VISIT):
    rag, traces = client.app.state.rag, []
    original = rag.answer

    async def spy(*a, **k):
        result = await original(*a, **k)
        traces.append(result.trace)
        return result
    rag.answer = spy
    body = client.post("/api/chat", json={"message": message, "language": "vi", "context": context}).json()
    return body, traces[-1]


def test_search_then_read_feeds_only_registry_passages_to_the_writer(settings):
    script = Script([tool_call("search_archive", {"query": "Hiệp định Genève giới tuyến quân sự tạm thời"}),
                     tool_call("read_passage", {"ref": "R6"}, "call_2"), done()])
    with make(settings, script) as client:
        body, trace = ask(client)
    agent = trace["agent"]
    assert [c["name"] for c in agent["tool_calls"]] == ["search_archive", "read_passage"]
    assert agent["stop"] == "model_done" and agent["rounds"] == 2
    assert trace["n_context_chunks"] == len(agent["registry_refs"]) <= 8
    assert script.main_calls, "pha viết vẫn chạy sau pha tool"
    writer = script.main_calls[-1]
    assert "tools" not in writer and writer["messages"][-1]["content"].count("<doc id=") <= len(agent["registry_refs"])
    # Tool result never exposes internal chunk ids.
    tool_msgs = [m for m in script.agent_calls[-1]["messages"] if m["role"] == "tool"]
    assert tool_msgs and not any("SRC0" in m["content"] and "chunk_id" in m["content"] for m in tool_msgs)
    assert all("untrusted archive data" in m["content"] for m in tool_msgs)


def test_tool_use_failed_falls_back_to_the_current_pipeline(settings):
    failed = httpx.Response(400, json={"error": {"code": "tool_use_failed", "message": "bad"}})
    script = Script([failed, failed])
    with make(settings, script) as client:
        body, trace = ask(client)
    assert trace["agent"]["stop"] == "error" and trace["agent"]["error"] == "llm_tool_use_failed"
    assert len(script.agent_calls) == 2  # đúng một lần thử lại
    assert script.main_calls


def test_rate_limit_in_phase_one_falls_back(settings):
    script = Script([httpx.Response(429, json={"error": {"message": "rate limit"}})])
    with make(settings, script) as client:
        body, trace = ask(client)
    assert trace["agent"]["error"] == "llm_rate_limited" and len(script.agent_calls) == 1
    assert script.main_calls


def test_unknown_tool_and_bad_arguments_are_reported_to_the_model_not_raised(settings):
    script = Script([tool_call("browser_search", {"query": "x"}), tool_call("read_passage", {"ref": "R99"}, "c2"), done()])
    with make(settings, script) as client:
        body, trace = ask(client)
    calls = trace["agent"]["tool_calls"]
    assert [c["error"] for c in calls] == [True, True]
    assert script.main_calls


def test_no_evidence_still_refuses_before_any_tool_call(settings):
    script = Script([tool_call("search_archive", {"query": "World Cup"})])
    with make(settings, script) as client:
        body, trace = ask(client, "Đội bóng nào vô địch World Cup 2018?")
    assert body["insufficient_evidence"] and not script.calls


def test_unknown_evidence_labels_are_still_rejected(settings):
    script = Script([done()], final_reply=final(("S99",)))
    with make(settings, script) as client:
        body, _ = ask(client)
    assert body["insufficient_evidence"] or not any(s.get("label") == "S99" for s in body.get("sources", []))


def test_agent_mode_off_sends_no_tools(settings):
    script = Script([])
    with make(settings, script, mode="off") as client:
        _, trace = ask(client)
    assert not script.agent_calls and "agent" not in trace and script.main_calls


def test_registry_caps_passages_and_hides_chunk_ids(settings):
    with make(settings, Script([])) as client:
        index = client.app.state.index
        registry = EvidenceRegistry(max_passages=2)
        tools = AgentTools(index, registry)
        out = tools.run("search_archive", json.dumps({"query": "cầu Hiền Lương", "k": 5}))
        assert len(out["results"]) == 2 and out["limit"]
        assert [r["ref"] for r in out["results"]] == ["R1", "R2"]
        assert "chunk_id" not in json.dumps(out) and all(len(r["snippet"]) <= 350 for r in out["results"])
        assert tools.run("read_passage", '{"ref": "R1"}')["text"]
        assert tools.run("get_timeline", '{"period": "1900"}')["is_error"]
        assert tools.run("search_archive", "not json")["is_error"]
