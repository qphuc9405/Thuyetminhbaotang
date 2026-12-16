from types import SimpleNamespace

from app.services.museum_catalogue import catalogue_answer


def catalogue():
    return {
        "bridge": {"title": "Cầu Hiền Lương", "stories": [{"title": {"vi": "Cây cầu hai màu sơn"}}]},
        "flag": {"title": "Kỳ đài Hiền Lương", "stories": [{"title": {"vi": "Người may và vá cờ"}}]},
        "museum": {"title": "Nhà trưng bày Vĩ tuyến 17", "topics": {"topics": [
            {"id": "topic-1", "title": {"vi": "Genève", "en": "Geneva"},
             "items": [{"label": {"vi": "Hiệp định đình chỉ chiến sự"}}]},
            {"id": "topic-2", "title": {"vi": "Vĩnh Linh"}},
            {"id": "topic-3", "title": {"vi": "Ký ức bờ Nam"}},
            {"id": "topic-4", "title": {"vi": "Quảng Trị sau 1972"}},
        ]}},
        "monument": {"title": "Tượng đài Khát vọng thống nhất", "paragraphs": ["Không gian tưởng niệm."]},
        "union": {"title": "Nhà Liên hợp", "paragraphs": ["Phòng họp giao ban."]},
    }


def test_site_overview_reads_current_five_zones():
    zones = catalogue()
    text, scope = catalogue_answer(zones, "Khu di tích Vĩ tuyến 17 có gì nổi bật?", "vi", None)
    assert scope == "site"
    assert "5 điểm" in text
    assert all(zone["title"] in text for zone in zones.values())
    assert "Cây cầu hai màu sơn" in text and "Dốc Miếu" not in text


def test_hall_and_theme_questions_use_the_displayed_items():
    zones = catalogue()
    text, scope = catalogue_answer(zones, "Nhà trưng bày có những hiện vật nào?", "vi", None)
    assert scope == "museum" and "4 chủ đề" in text and "Hiệp định đình chỉ chiến sự" in text
    visit = SimpleNamespace(ids=SimpleNamespace(zone_id="museum", topic_id="topic-1", item_id=None))
    text, scope = catalogue_answer(zones, "Ở đây có gì?", "vi", visit)
    assert scope == "topic-1" and "Hiệp định đình chỉ chiến sự" in text
    assert "Ký ức bờ Nam" not in text


def test_detail_and_unrelated_queries_are_not_answered_by_the_catalogue():
    zones = catalogue()
    for question in ("Vì sao cầu Hiền Lương có hai màu?", "Dốc Miếu có gì nổi bật?",
                     "Nhà trưng bày nằm ở bờ nào?", "Nhà Liên hợp mở cửa mấy giờ?"):
        assert catalogue_answer(zones, question, "vi", None) is None


def test_catalogue_count_tracks_active_entries():
    zones = catalogue()
    del zones["union"]
    text, _ = catalogue_answer(zones, "hu di tích Vĩ tuyến 17 có gì nổi bật?", "vi", None)
    assert "4 điểm" in text and "Nhà Liên hợp" not in text
