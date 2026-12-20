"""Phạm vi hiện vật: citation bài báo web khớp theo URL nhưng không tràn sang chunk/nguồn khác."""
import json

from app.schemas import VisitContext
from app.services.visit_context import ContextManager, _matches_citation, _norm_url

URL = "https://special.nhandan.vn/di-tim-ben-do-liet-si-ben-ven-bo-Hien-Luong/index.html"
WEB = {"source_id": "WEB014", "source_type": "WEB_ARTICLE", "provision": "Báo Nhân Dân, 2024", "url": URL}


def chunk(cid, source_id="WEB014", url="http://WWW.special.nhandan.vn/di-tim-ben-do-liet-si-ben-ven-bo-hien-luong/index.html/",
          zone="museum", topic="topic-3", item=None, source_type="WEB_ARTICLE"):
    return {"chunk_id": cid, "source_id": source_id, "source_type": source_type, "source_url": url,
            "section": "Bến đò C", "provision": None, "printed_page": None,
            "zone_id": zone, "topic_id": topic, "item_id": item}


def test_norm_url_ignores_scheme_www_case_and_trailing_slash():
    assert _norm_url("HTTPS://www.Example.vn/a/") == _norm_url("http://example.vn/a") == "example.vn/a"
    assert _norm_url(None) == _norm_url("") == ""


def test_web_citation_matches_by_url_within_scope():
    assert _matches_citation(chunk("c1"), [WEB], ("museum", "topic-3", "do-du-kich"))
    # Không có phạm vi hoặc URL khác thì không khớp (provision "tên báo, năm" vẫn không đủ).
    assert not _matches_citation(chunk("c1"), [WEB])
    assert not _matches_citation(chunk("c1", url="https://nhandan.vn/khac"), [WEB], ("museum", "topic-3", None))


def test_web_citation_does_not_spill_to_other_sources_or_zones():
    scope = ("museum", "topic-3", "do-du-kich")
    # Cùng URL nhưng khác source_id: không khớp.
    assert not _matches_citation(chunk("c2", source_id="WEB006"), [WEB], scope)
    # Cùng nguồn nhưng siêu dữ liệu nhập kho đặt chunk ở khu/chủ đề/hiện vật khác: không khớp.
    assert not _matches_citation(chunk("c3", zone="bridge", topic=None), [WEB], ("union", None, None))
    assert not _matches_citation(chunk("c3", zone="bridge", topic=None), [WEB], scope)
    assert not _matches_citation(chunk("c4", topic="topic-4"), [WEB], scope)
    assert not _matches_citation(chunk("c5", item="choi-co"), [WEB], scope)
    # Chunk chưa có khu trong siêu dữ liệu: không đoán, không khớp.
    assert not _matches_citation(chunk("c6", zone=None, topic=None), [WEB], scope)


def test_historical_document_url_rule_unchanged():
    doc = {"source_id": "DOC001", "url": "https://avalon.law.yale.edu/20th_century/inch001.asp", "provision": "x"}
    assert _matches_citation(chunk("d1", source_id="DOC001", url=None, zone=None, topic=None,
                                   source_type="HISTORICAL_DOCUMENT"), [doc])


def test_context_manager_anchors_web_article_only_in_cited_item(tmp_path):
    zones = {"museum": {"label": "Nhà trưng bày", "topics": {"intro": {"id": "khanh-tiet"}, "topics": [{
        "id": "topic-3", "overview": {}, "items": [
            {"id": "do-du-kich", "label": "Đò", "citations": [WEB]},
            {"id": "thu-tu", "label": "Thư", "citations": []}]}]}},
        "union": {"label": "Nhà Liên hợp", "citations": [WEB]}}
    path = tmp_path / "zones.json"
    path.write_text(json.dumps(zones), encoding="utf-8")
    chunks = [chunk("own"), chunk("other-src", source_id="WEB006"), chunk("union-part", zone="union", topic=None)]
    visits = ContextManager(path, chunks, {})
    ferry = visits.resolve(VisitContext(zone_id="museum", topic_id="topic-3", item_id="do-du-kich"), "vi")
    assert ferry.anchor_ids == {"own"}
    letters = visits.resolve(VisitContext(zone_id="museum", topic_id="topic-3", item_id="thu-tu"), "vi")
    assert not letters.anchor_ids
    union = visits.resolve(VisitContext(zone_id="union"), "vi")
    assert "own" not in union.anchor_ids and "other-src" not in union.anchor_ids


def test_mentioned_zones_recognizes_donbienphong():
    from app.services.visit_context import mentioned_zones
    assert mentioned_zones("Đồn Công an Hiền Lương làm nhiệm vụ gì?", comparison=False) == ("donbienphong",)
    assert mentioned_zones("Đổi bờ ngày chẵn, ngày lẻ là gì?", comparison=False) == ("donbienphong",)
    assert mentioned_zones("Đồn Xuân Hòa nằm ở đâu?", comparison=False) == ("donbienphong",)
    assert mentioned_zones("What did the border police post do?", comparison=False) == ("donbienphong",)
    assert mentioned_zones("贤良公安边防站承担什么任务？", comparison=False) == ("donbienphong",)
