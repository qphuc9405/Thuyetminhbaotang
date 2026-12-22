"""Hiểu câu hỏi về bảo tàng và điều hướng khách: có gì, ở đâu, đi đâu tiếp, tổng quan.

Bộ câu hỏi lấy nguyên văn từ log dùng thử ngày 22/12/2026 (15 câu). Câu về bảo tàng trả lời bằng danh mục trưng bày,
kèm nút điều hướng, không gọi LLM; câu lịch sử vẫn đi luồng cũ và không bao giờ bị nhận nhầm.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.schemas import VisitContext
from app.services.museum_intent import classify
from app.services.text_utils import fix_ocr

from tests.test_museum_agent import Script, ask, final, make

pytestmark = pytest.mark.integration
EVAL = Path(__file__).resolve().parents[2] / "tests/evaluation"

# (câu hỏi trong log, nơi khách đứng, loại đúng, khoá phải có trong nút điều hướng)
LOG_22_12 = [
    ("Khu di tích Vĩ tuyến 17 có gì nổi bật?", None, "overview", ["bridge", "museum"]),
    ("Tôi nên bắt đầu tham quan từ đâu?", None, "route", ["bridge"]),
    ("Nhà trưng bày có những chủ đề nào?", {"zone_id": "museum"}, "inventory", ["museum/topic-1", "museum/topic-4"]),
    ("Loa phát thanh ở hai bờ dùng để làm gì?", {"zone_id": "museum"}, "history", []),
    ("Cột mốc khu phi quân sự đầu tiên được cắm ở đâu?", {"zone_id": "museum"}, "history", []),
    ("Mẹ Ngô Thị Diệm đã làm gì cho lá cờ?", {"zone_id": "museum"}, "history", []),
    ("Bảo tàng có hiện vật nào về loa phát thanh không?", {"zone_id": "museum"}, "inventory", ["museum/topic-2/choi-loa"]),
    ("Ở đây có câu chuyện nào về các bà mẹ vá cờ không?", {"zone_id": "museum"}, "inventory", ["museum/topic-2/me-va-co"]),
    ("Nhà trưng bày có mấy chủ đề, đó là những chủ đề nào?", {"zone_id": "museum"}, "inventory", ["museum/topic-2"]),
    ("Ở Kỳ đài có những câu chuyện nào?", {"zone_id": "museum"}, "inventory", ["flag/choi-co", "flag/me-diem"]),
    ("Khu di tích gồm những điểm tham quan nào?", None, "overview", ["union", "donbienphong"]),
    ("Chủ đề 2 trưng bày những hiện vật gì?", None, "inventory", ["museum/topic-2/choi-loa", "museum/topic-2/hanh-ly"]),
    ("Muốn xem chuyện chọi loa thì đi đến khu nào?", None, "locate", ["museum/topic-2/choi-loa"]),
    ("Câu chuyện đổi bờ ngày chẵn ngày lẻ nằm ở đâu?", None, "locate", ["bridge/doi-bo"]),
    ("Hiện vật mẹ Vĩnh Linh vá cờ được trưng bày ở chủ đề nào", None, "locate", ["museum/topic-2/me-va-co"]),
]

# Câu lịch sử có chữ "ở đâu", "bao nhiêu", "có", tên khu: KHÔNG được trả lời bằng danh mục.
HISTORY = [
    "Cầu Hiền Lương bị đánh sập năm nào?", "Vì sao cầu có hai màu sơn?", "Cột cờ năm 1962 cao bao nhiêu?",
    "O Nhạn là ai?", "Loa 500W nghe xa bao nhiêu km?", "Hiệp định Genève quy định gì về khu phi quân sự?",
    "Nhà trưng bày Vĩ tuyến 17 có mấy không gian chính theo Cục Di sản?",
    "Theo hồ sơ, nhà trưng bày có bao nhiêu hiện vật?", "Kỳ đài Hiền Lương thuộc bờ nào?",
    "Mẹ Diệm vá cờ như thế nào?", "What colours was the bridge painted?", "这座桥为什么有两种颜色？",
    "Phóng sự ảnh VOV5 năm 2025 giới thiệu những hiện vật nào trong nhà trưng bày?",
    "Đợt tu bổ Kỳ đài năm 2025 gồm những hạng mục gì?",
]


@pytest.mark.parametrize("message,at,kind,keys", LOG_22_12, ids=[f"log{i:02d}" for i in range(1, 16)])
def test_log_questions_are_understood_and_navigate_to_the_right_place(settings, message, at, kind, keys):
    script = Script([])
    with make(settings, script) as client:
        body, trace = ask(client, message, at)
        st = client.app.state
        visit = st.visits.resolve(VisitContext(**at), "vi") if at else None
        assert classify(message, st.catalog, visit).kind == kind
    if kind == "history":
        assert body["mode"] != "catalog"
        return
    assert body["mode"] == "catalog" and not body["insufficient_evidence"]
    assert not script.calls, "câu về bảo tàng trả lời bằng danh mục, không gọi LLM"
    nav_keys = [n["key"] for n in body["navigation"]]
    assert all(key in nav_keys for key in keys)
    assert all(n["href"].startswith("#") and n["label"] for n in body["navigation"])


def test_history_questions_are_never_answered_from_the_catalog(settings):
    with make(settings, Script([])) as client:
        cat = client.app.state.catalog
        wrong = [q for q in HISTORY if classify(q, cat).kind != "history"]
    assert wrong == []


def test_existing_evaluation_questions_keep_the_history_route(settings):
    """Bộ Q200 và 5 khu (276 câu) được viết cho luồng tư liệu: không câu nào bị chuyển sang danh mục."""
    q200 = json.loads((EVAL / "rag_q200_dataset.json").read_text(encoding="utf-8"))["items"]
    five = json.loads((EVAL / "five_zones_cases.json").read_text(encoding="utf-8"))
    with make(settings, Script([])) as client:
        st = client.app.state
        moved = []
        for it in q200:
            visit = st.visits.resolve(VisitContext(**it["context"]), "vi") if it.get("context") else None
            if classify(it["question"], st.catalog, visit).kind != "history":
                moved.append(it["test_id"])
        for zone, rows in five.items():
            for case in rows:
                visit = st.visits.resolve(VisitContext(**{"zone_id": zone, **(case.get("scope") or {})}), "vi")
                if classify(case["q"], st.catalog, visit).kind != "history":
                    moved.append(case["q"])
    assert moved == []


@pytest.mark.parametrize("message,lang,at,href", [
    ("Where can I see the loudspeaker contest?", "en", {"zone_id": "bridge"}, "#museum/topic-2/choi-loa"),
    ("展馆里有关于喇叭的展品吗？", "zh", {"zone_id": "flag"}, "#museum/topic-2/choi-loa"),
    ("Bà Nguyễn Thị Diệm được kể ở khu nào?", "vi", None, "#flag/me-diem"),   # tên gọi khác của mẹ Ngô Thị Diệm
])
def test_navigation_works_in_three_languages_and_with_name_variants(settings, message, lang, at, href):
    with make(settings, Script([])) as client:
        body, _ = ask(client, message, at, language=lang)
    assert body["mode"] == "catalog" and href in [n["href"] for n in body["navigation"]]


def test_same_story_in_two_places_gets_both_buttons(settings):
    with make(settings, Script([])) as client:
        body, _ = ask(client, "Hiện vật mẹ Vĩnh Linh vá cờ được trưng bày ở chủ đề nào")
    hrefs = [n["href"] for n in body["navigation"]]
    assert hrefs[0] == "#museum/topic-2/me-va-co" and "#flag/me-diem" in hrefs
    assert "Kỳ đài Hiền Lương" in body["answer"]


def test_route_suggests_the_next_zone_from_where_the_visitor_stands(settings):
    with make(settings, Script([])) as client:
        start, _ = ask(client, "Tôi nên bắt đầu tham quan từ đâu?")
        nxt, _ = ask(client, "Nên đi đâu tiếp?", {"zone_id": "flag"})
    assert start["navigation"][0]["href"] == "#bridge"
    assert nxt["navigation"][0]["href"] == "#monument" and "#flag" not in [n["href"] for n in nxt["navigation"]]


def test_history_answer_carries_buttons_to_the_exhibits_it_cites(settings):
    script = Script([], final_reply=final(("S1",)))
    with make(settings, script, mode="off") as client:
        body, trace = ask(client, "Loa phát thanh ở hai bờ dùng để làm gì?", {"zone_id": "bridge"})
    assert body["mode"] != "catalog" and "navigation" in body
    assert all(n["href"].startswith("#") and n["href"] != "#bridge" for n in body["navigation"])
    assert trace.get("navigation") == [n["key"] for n in body["navigation"]]


def test_ocr_fixes_only_known_words():
    assert fix_ocr("Cột cờ Hiển Lương bên cẩu Hiền Lương, Tour DA1Z, cao 38,6 m") == \
        "Cột cờ Hiền Lương bên cầu Hiền Lương, Tour DMZ, cao 38,6 m"
    assert fix_ocr("ông Hiển, năm 1962") == "ông Hiển, năm 1962"
