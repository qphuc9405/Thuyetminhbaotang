"""Câu chỉ hỏi khía cạnh ("tốn bao nhiêu nhân lực") phải bám chủ đề đang nói, không lấy số liệu của sự kiện khác."""
import asyncio

import pytest

from app.schemas import VisitContext
from app.services.rag_service import is_followup, lacks_subject

HISTORY = [{"role": "user", "content": "Vì sao cầu Hiền Lương có hai màu sơn?", "place": None},
           {"role": "assistant", "content": "Cầu có hai màu sơn vì cuộc “chọi màu sơn” giữa hai bờ."}]


@pytest.mark.parametrize("q", ["tốn bao nhiêu nhân lực", "cần bao nhiêu thợ", "kéo dài bao lâu", "Huy động bao nhiêu người tham gia?"])
def test_aspect_only_questions_are_followups(q):
    assert lacks_subject(q) and is_followup(q)


@pytest.mark.parametrize("q", ["Cầu Hiền Lương dài bao nhiêu mét?", "Có bao nhiêu người đào địa đạo Vịnh Mốc?",
                               "Hiệp định được ký ở đâu?", "O Nhạn là ai?", "o nhạn là ai", "bà Thọ là ai", "ông Công là ai", "How many workers painted the bridge?", ""])
def test_questions_with_a_subject_are_untouched(q):
    assert not lacks_subject(q)


@pytest.mark.parametrize("place, history", [
    (None, HISTORY), ({"zone_id": "bridge"}, HISTORY),
    ({"zone_id": "bridge", "item_id": "cau-hai-mau"}, []),
    ({"zone_id": "museum", "topic_id": "topic-2", "item_id": "choi-son"}, HISTORY)])
def test_manpower_stays_on_the_bridge_painting(client, monkeypatch, place, history):
    rag = client.app.state.rag
    monkeypatch.setattr(rag, "concierge", None)
    visit = rag.visits.resolve(VisitContext(**place), "vi") if place else None
    trace = asyncio.run(rag._answer_once("tốn bao nhiêu nhân lực", "vi", history, visit)).trace
    ids = [r["chunk_id"] for r in trace["retrieved"]]
    assert ids[0] == "SRC001-0437"      # 45 thợ, 2 máy phun sơn
    assert "SRC001-0066" not in ids     # 112.000 quân, Điện Biên Phủ
