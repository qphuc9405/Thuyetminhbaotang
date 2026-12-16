"""Regressions for source selection before the guide model writes its answer."""
import asyncio
import json
from types import SimpleNamespace

import pytest

from app.config import Settings
from app.schemas import VisitContext
from app.services.rag_service import RagService
from app.services.retrieval_service import ImageIndex, RetrievalIndex
from app.services.text_utils import fold
from app.services.visit_context import ContextManager


@pytest.fixture
def guide(tmp_path):
    rows = [
        ("bridge-early", "bridge", "Những lần bắc cầu trước 1952",
         "Địa phương tổ chức bắc một cây cầu vào năm 1928, trước nhiều lần làm lại."),
        ("bridge-later", "bridge", "Các đời cầu Hiền Lương",
         "Cầu Hiền Lương có một cầu bê tông xây năm 1974 và một cầu giao thông xây từ năm 1996."),
        ("monument-stone", "monument", "Đá xanh và kích thước tượng",
         "Hai hình tượng chính được tạo từ đá xanh Thanh Hóa."),
        ("monument-meaning", "monument", "Tượng đài Khát vọng thống nhất",
         "Hình tượng người mẹ và người con thể hiện niềm tin vào ngày thống nhất."),
        ("flag-work", "flag", "Người may cờ và người vá cờ",
         "Bà Nguyễn Thị Diệm được nhắc tới trong câu chuyện vá cờ. Nguyễn Đức Lãng làm công việc may cờ."),
        ("flag-pole", "flag", "Kỳ đài Hiền Lương",
         "Theo Báo Quân đội nhân dân, năm 1962 cột cờ cao 38,6 mét được dựng ở phía bắc."),
        ("union-foreign", "union", "Joint Commission House",
         "The Joint Commission House was the site of coordination meetings and joint supervision."),
    ]
    chunks = [
        {"chunk_id": cid, "zone_id": zone, "chapter": title, "section": title, "language": "en" if cid.endswith("foreign") else "vi",
         "source_id": cid, "source_title": title, "source_type": "REFERENCE_WORK",
         "verification_status": "reviewed_verified", "content": content, "folded": fold(content)}
        for cid, zone, title, content in rows
    ]
    zones = {
        "bridge": {"label": {"vi": "Cầu Hiền Lương"}},
        "monument": {"label": {"vi": "Tượng đài Khát vọng thống nhất", "en": "Reunification Monument"}},
        "flag": {"label": {"vi": "Kỳ đài Hiền Lương"}},
        "union": {"label": {"vi": "Nhà Liên hợp", "en": "Joint Commission House"}},
    }
    path = tmp_path / "zones.json"
    path.write_text(json.dumps(zones), encoding="utf-8")

    class Model:
        async def chat(self, messages, **kwargs):
            return SimpleNamespace(content='{"answer":"","used_sources":[],"explanation":""}',
                                   model="test-ollama", elapsed_ms=0, usage=None)

    settings = Settings(_env_file=None, chat_mode="rag_reference", embedding_backend="tfidf", rag_retrieval_mode="sparse")
    visits = ContextManager(path, chunks, {})
    return RagService(settings, RetrievalIndex(chunks, settings=settings), ImageIndex([]), Model(), {}, visits=visits)


def ask(guide, message, zone, language="vi", history=None):
    scope = guide.visits.resolve(VisitContext(zone_id=zone), language)
    return asyncio.run(guide.answer(message, language, history, scope)).trace["context_chunk_ids"]


@pytest.mark.parametrize(("question", "zone", "language", "primary"), [
    ("Tượng làm bằng gì?", "monument", "vi", "monument-stone"),
    ("What is the statue made of?", "monument", "en", "monument-stone"),
    ("Tượng đài Khát vọng thống nhất dùng chất liệu gì?", "flag", "vi", "monument-stone"),
    ("Cầu Hiền Lương được xây lần đầu khi nào?", "monument", "vi", "bridge-early"),
    ("Ai may và vá cờ ở Kỳ đài Hiền Lương?", "flag", "vi", "flag-work"),
    ("Nhà Liên hợp dùng để làm gì?", "monument", "vi", "union-foreign"),
])
def test_reference_search_finds_requested_fact(guide, question, zone, language, primary):
    assert ask(guide, question, zone, language)[0] == primary


def test_reference_search_resolves_followup_subject(guide):
    history = [{"role": "user", "content": "Tượng đài Khát vọng thống nhất có ý nghĩa gì?"}]
    assert ask(guide, "Còn làm bằng gì?", "monument", history=history)[0] == "monument-stone"


@pytest.mark.parametrize("question", ["Chuyện gì xảy ra với cột cờ năm 1967?", "Thủ đô của Pháp là gì?"])
def test_reference_search_does_not_fill_context_with_a_related_topic(guide, question):
    assert ask(guide, question, "flag") == []
