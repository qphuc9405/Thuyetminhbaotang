"""Xác thực vị trí tham quan theo dữ liệu chính thức và nối đến chunk SQLite."""
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path

from ..schemas import VisitContext
from .text_utils import fold

log = logging.getLogger(__name__)
HERE = re.compile(
    r"(?:hiện vật|đồ vật|chủ đề|nơi|khu vực|câu chuyện) này|ở đây|tại đây|"
    r"this (?:artifact|exhibit|item|room|place|topic|story)|\bhere\b|"
    r"这个展品|这件展品|这里|这个主题|这件文物", re.I)
LINE_RANGE = re.compile(r"dòng (\d+)(?:[–-](\d+))?")


@dataclass(frozen=True)
class VisitScope:
    ids: VisitContext
    label: str
    search_label: str
    chunk_ids: frozenset[str]
    anchor_ids: frozenset[str]
    story_summary: str = ""


def _label(node: dict, default="") -> dict:
    label = node.get("label") or node.get("title_i18n") or node.get("title") or default
    return label if isinstance(label, dict) else {"vi": label}


def _norm_url(url: str | None) -> str:
    """So khớp URL bài báo: bỏ scheme, www., dấu / cuối; không phân biệt hoa thường."""
    if not url:
        return ""
    url = re.sub(r"^[a-z][a-z0-9+.-]*://", "", url.strip().lower())
    return url.removeprefix("www.").rstrip("/")


def _url_within_scope(chunk: dict, scope: tuple | None) -> bool:
    # Một bài báo có thể nói về nhiều khu. Chỉ nhận chunk mà siêu dữ liệu nhập kho đặt đúng khu
    # và không mâu thuẫn chủ đề/hiện vật, để citation web không kéo theo cả bài.
    if scope is None:
        return False
    zone, topic, item = scope
    if chunk.get("zone_id") != zone:
        return False
    if topic is not None and chunk.get("topic_id") not in (None, topic):
        return False
    return item is None or chunk.get("item_id") in (None, item)


def _matches_citation(chunk: dict, refs: list[dict], scope: tuple | None = None) -> bool:
    for ref in refs:
        if ref.get("source_id") != chunk["source_id"]:
            continue
        if ref.get("section"):
            if ref["section"] == chunk.get("section"):
                return True
            continue
        page = ref.get("printed_page")
        first = chunk.get("printed_page")
        if page is not None:
            if first is not None and first <= page <= (chunk.get("printed_page_end") or first):
                return True
            continue
        provision = ref.get("provision")
        chunk_provision = chunk.get("provision")
        if provision and provision == chunk_provision:
            return True
        ref_lines = LINE_RANGE.fullmatch(provision or "")
        chunk_lines = LINE_RANGE.fullmatch(chunk_provision or "")
        if ref_lines and chunk_lines:
            first, last = chunk_lines.groups()
            ref_first, ref_last = ref_lines.groups()
            if int(first) <= int(ref_last or ref_first) and int(ref_first) <= int(last or first):
                return True
        if ref.get("url") and chunk.get("source_type") == "HISTORICAL_DOCUMENT":
            # Nguồn của tủ trưng bày có thể trỏ cả văn kiện, còn SQLite lưu từng điều.
            return True
        url = _norm_url(ref.get("url"))
        if url and url == _norm_url(chunk.get("source_url")) and _url_within_scope(chunk, scope):
            # Citation bài báo ghi "tên báo, năm" ở provision nên không khớp theo provision.
            return True
    return False


class ContextManager:
    def __init__(self, path: Path, chunks: list[dict], image_links: dict[str, list[tuple[str, str]]],
                 event_links: dict[str, set[str]] | None = None):
        self.scopes: dict[tuple, tuple[dict, frozenset[str], frozenset[str]]] = {}
        self.story_text: dict[tuple[str, str], dict] = {}
        event_links = event_links or {}
        self.catalogue_zones: dict = {}
        try:
            zones = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            log.warning("Không đọc được zones.json. Chat vẫn dùng truy xuất toàn kho.")
            return
        if not isinstance(zones, dict):
            return
        self.catalogue_zones = zones
        refs_path = path.with_name("visit_evidence.json")
        extra_refs = json.loads(refs_path.read_text(encoding="utf-8")) if refs_path.is_file() else {}

        def add(zone, topic, item, node, evidence):
            refs = [ref for n in evidence for ref in n.get("citations", []) if ref.get("verified_anchor") is not False]
            if topic is None and item is None:
                refs.extend(extra_refs.get(zone, []))
            for n in evidence:
                if n.get("event_id") and n.get("printed_page") is not None:
                    refs.append(n)
            images = {im for n in evidence for im in n.get("image_ids", [])}
            images.update(im["image_id"] for n in evidence for im in n.get("images", []))
            notes = {note for n in evidence for note in n.get("notes", [])}
            linked = {cid for cid, values in image_links.items()
                      if any(im in images and basis != "topic_corroborated" for im, basis in values)}
            event_chunks = {cid for n in evidence for cid in event_links.get(n.get("event_id", ""), ())}
            anchors = frozenset(c["chunk_id"] for c in chunks if c["chunk_id"] in event_chunks or _matches_citation(c, refs, (zone, topic, item)) or (
                c.get("zone_id") == zone and (topic is None or c.get("topic_id") == topic)
                and (item is None or c.get("item_id") == item)
            ))
            supporting = frozenset(
                c["chunk_id"] for c in chunks
                if c["chunk_id"] in notes | linked or images.intersection(c.get("image_ids") or []))
            self.scopes[(zone, topic, item)] = _label(node), anchors | supporting, anchors

        for zone_id, zone in zones.items():
            stories = zone.get("stories", [])
            events = zone.get("events", [])
            add(zone_id, None, None, zone, [zone, *stories, *events])
            for story in stories:
                if story.get("id"):
                    self.story_text[(zone_id, story["id"])] = story
            for node in [*stories, *events]:
                add(zone_id, None, node.get("id") or node["event_id"], node, [node])
            if zone_id == "museum" and zone.get("topics"):
                hall = zone["topics"]
                intro = hall["intro"]
                add(zone_id, None, intro["id"], intro, [intro])
                for topic in hall["topics"]:
                    add(zone_id, topic["id"], None, topic, [topic.get("overview") or {}, *topic["items"]])
                    for item in topic["items"]:
                        add(zone_id, topic["id"], item["id"], item, [item])
                # Khu Nhà trưng bày dùng bằng chứng của gian khánh tiết và cả bốn chủ đề.
                parent = (zone_id, None, None)
                label, related, anchors = self.scopes[parent]
                for (scope_zone, _, _), (_, child_related, child_anchors) in self.scopes.items():
                    if scope_zone == zone_id:
                        related |= child_related
                        anchors |= child_anchors
                self.scopes[parent] = label, related, anchors

    def has_scope(self, zone: str, topic: str | None, item: str | None) -> bool:
        return (zone, topic, item) in self.scopes

    def resolve(self, ids: VisitContext | None, language: str) -> VisitScope | None:
        if ids is None:
            return None
        match = self.scopes.get((ids.zone_id, ids.topic_id, ids.item_id))
        if match is None:
            return None
        labels, chunks, anchors = match
        label = labels.get(language) or labels.get("vi") or ""
        story = self.story_text.get((ids.zone_id, ids.item_id or ""), {})
        body = story.get("body") or {}
        summary = (body.get(language) or body.get("vi") or []) if isinstance(body, dict) else []
        if isinstance(summary, list):
            summary = " ".join(line for line in summary if isinstance(line, str))
        return VisitScope(ids, label, labels.get("vi") or label, chunks, anchors,
                          summary if isinstance(summary, str) else "")


_ZONE_NAMES = {key: re.compile(pattern) for key, pattern in {
    "bridge": r"\bcau (?:hien luong|phuc dung|lich su|hai mau)\b|\bsong ben hai\b|\bhien luong bridge\b|贤良桥|边海河",
    "flag": r"\b(?:ky dai|cot co|dau co|choi co)\b|\bflag[ -]?pole\b|旗杆|旗台",
    "museum": r"\b(?:nha trung bay|gian khanh tiet)\b|\bexhibition (?:hall|house)\b|展馆|展览馆",
    "monument": r"\b(?:cum )?tuong dai\b|\b(?:unification|reunification) monument\b|统一纪念碑|统一愿望纪念碑|渴望统一纪念碑",
    "union": r"\b(?:nha lien hop|to (?:quoc te )?76)\b|\bjoint commission house\b|联合委员会会所",
}.items()}


def mentioned_zones(message: str, comparison: bool) -> tuple[str, ...]:
    query = fold(message)
    matches = [(match.start(), zone) for zone, pattern in _ZONE_NAMES.items() if (match := pattern.search(query))]
    if comparison:
        return tuple(zone for _, zone in sorted(matches))
    # Cầu và sông thường chỉ định vị công trình được hỏi.
    specific = [(pos, zone) for pos, zone in matches if zone != "bridge"]
    return tuple(zone for _, zone in sorted(specific or matches)[:1])
