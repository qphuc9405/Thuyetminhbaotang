"""Hỏi lại khách khi câu thiếu chủ thể và không biết khách nói việc gì."""
import asyncio
import json
from pathlib import Path

import pytest

from app.schemas import VisitContext
from app.services import clarify
from app.services.rag_service import lacks_subject

ASKED = [{"role": "user", "content": "tốn bao nhiêu nhân lực"},
         {"role": "assistant", "content": clarify.ASK["vi"], "insufficient": True, "clarify": True}]


def ask(client, monkeypatch, message, history=(), place=None):
    rag = client.app.state.rag
    monkeypatch.setattr(rag, "concierge", None)
    visit = rag.visits.resolve(VisitContext(**place), "vi") if place else None
    return asyncio.run(rag._answer_once(message, "auto", list(history), visit))


@pytest.mark.parametrize("message, lang", [("tốn bao nhiêu nhân lực", "vi"), ("kết quả ra sao?", "vi"),
                                           ("How many workers did it take?", "en"), ("多久？", "zh")])
def test_asks_back_without_calling_the_model(client, monkeypatch, message, lang):
    result = ask(client, monkeypatch, message, place={"zone_id": "bridge"})
    assert result.payload["mode"] == "clarify" and result.payload["answer"] == clarify.ASK[lang]
    assert len(result.payload["suggestions"]) >= 2 and not client.fake.llm_calls


@pytest.mark.parametrize("message, history, place", [
    ("tốn bao nhiêu nhân lực", [{"role": "user", "content": "Vì sao cầu Hiền Lương có hai màu sơn?"},
                                {"role": "assistant", "content": "Vì cuộc chọi màu sơn."}], None),  # đã biết chủ đề
    ("tốn bao nhiêu nhân lực", [], {"zone_id": "bridge", "item_id": "cau-hai-mau"}),                 # đang xem hiện vật
    ("có gì", [], {"zone_id": "bridge"}),
    ("Sơn cầu Hiền Lương tốn bao nhiêu nhân lực?", [], None)])
def test_does_not_ask_back_when_the_topic_is_known(client, monkeypatch, message, history, place):
    assert ask(client, monkeypatch, message, history, place).payload["mode"] != "clarify"


def test_evaluation_questions_are_not_mistaken_for_vague_ones():
    """Rà toàn bộ câu hỏi đánh giá: chỉ câu nối tiếp thật sự ("Vì sao vậy?") mới bị coi là thiếu chủ thể."""
    vague = set()

    def walk(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if key in ("q", "question", "message", "query") and isinstance(value, str):
                    if lacks_subject(value) or clarify.bare_foreign(value):
                        vague.add(value)
                else:
                    walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)
    for path in (Path(__file__).resolve().parents[2] / "tests/evaluation").glob("*.json"):
        walk(json.loads(path.read_text(encoding="utf-8")))
    assert vague <= {"Vì sao vậy?"}


def test_typed_reply_is_joined_with_the_original_question():
    assert clarify.merge_reply("sơn cầu", ASKED) == "Phía Nam điều bao nhiêu thợ sơn cầu Hiền Lương?"
    assert clarify.merge_reply("đào địa đạo", ASKED) == "đào địa đạo tốn bao nhiêu nhân lực"
    assert clarify.merge_reply("Cầu Hiền Lương xây năm nào?", ASKED) == "Cầu Hiền Lương xây năm nào?"
    assert clarify.merge_reply("thôi", ASKED) == "thôi"
    assert clarify.merge_reply("sơn cầu", []) == "sơn cầu"


def test_nearby_event_comes_first_and_every_language_is_complete():
    assert "chọi cờ" in clarify.options("diễn ra thế nào", "vi", "flag")[0]
    assert all(set(row) == {"vi", "en", "zh"} for rows in clarify.OPTIONS.values() for _, row in rows)


def test_clarify_turn_is_stored_and_the_reply_uses_it(client, monkeypatch):
    seen = []
    rag = client.app.state.rag
    original = rag.answer

    async def spy(message, language, history, *args, **kwargs):
        seen.append(history)
        return await original(message, language, history, *args, **kwargs)
    monkeypatch.setattr(rag, "answer", spy)
    body = {"language": "vi", "session_id": "clarify-test-1"}
    first = client.post("/api/chat", json={**body, "message": "tốn bao nhiêu nhân lực"}).json()
    assert first["mode"] == "clarify" and first["suggestions"]
    client.post("/api/chat", json={**body, "message": "sơn cầu"})
    assert seen[1][-1]["clarify"] is True
