"""Xác thực vị trí tham quan theo dữ liệu chính thức và nối đến chunk SQLite."""
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path

from ..schemas import VisitContext

log = logging.getLogger(__name__)
HERE = re.compile(
    r"(?:hiện vật|đồ vật|chủ đề|nơi|khu vực|câu chuyện) này|ở đây|tại đây|"
    r"this (?:artifact|exhibit|item|room|place|topic|story)|\bhere\b|"
    r"这个展品|这件展品|这里|这个主题|这件文物", re.I)


@dataclass(frozen=True)
class VisitScope:
    ids: VisitContext
    label: str
    search_label: str
    chunk_ids: frozenset[str]
    anchor_ids: frozenset[str]


def _label(node: dict, default="") -> dict:
    label = node.get("label") or node.get("title_i18n") or node.get("title") or default
    return label if isinstance(label, dict) else {"vi": label}


def _matches_citation(chunk: dict, refs: list[dict]) -> bool:
    for ref in refs:
        if ref.get("source_id") != chunk["source_id"]:
            continue
        page = ref.get("printed_page")
        first = chunk.get("printed_page")
        if page is not None:
            if first is not None and first <= page <= (chunk.get("printed_page_end") or first):
                return True
        elif ref.get("provision") == chunk.get("provision") and ref.get("provision"):
            return True
        elif ref.get("url") and chunk.get("source_type") == "HISTORICAL_DOCUMENT":
            # Nguồn của tủ trưng bày có thể trỏ cả văn kiện, còn SQLite lưu từng điều.
            return True
    return False


class ContextManager:
    def __init__(self, path: Path, chunks: list[dict], image_links: dict[str, list[tuple[str, str]]]):
        self.scopes: dict[tuple, tuple[dict, frozenset[str], frozenset[str]]] = {}
        try:
            zones = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            log.warning("Không đọc được zones.json. Chat vẫn dùng truy xuất toàn kho.")
            return
        if not isinstance(zones, dict):
            return

        def add(zone, topic, item, node, evidence):
            refs = [ref for n in evidence for ref in n.get("citations", []) if ref.get("verified_anchor") is not False]
            for n in evidence:
                if n.get("event_id") and n.get("printed_page") is not None:
                    refs.append(n)
            images = {im for n in evidence for im in n.get("image_ids", [])}
            images.update(im["image_id"] for n in evidence for im in n.get("images", []))
            notes = {note for n in evidence for note in n.get("notes", [])}
            linked = {cid for cid, values in image_links.items()
                      if any(im in images and basis != "topic_corroborated" for im, basis in values)}
            anchors = frozenset(c["chunk_id"] for c in chunks if _matches_citation(c, refs) or (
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
            for node in [*stories, *events]:
                add(zone_id, None, node.get("id") or node["event_id"], node, [node])
            if zone_id == "museum" and zone.get("topics"):
                hall = zone["topics"]
                intro = hall["intro"]
                add(zone_id, None, intro["id"], intro, [intro])
                for topic in hall["topics"]:
                    add(zone_id, topic["id"], None, topic, topic["items"])
                    for item in topic["items"]:
                        add(zone_id, topic["id"], item["id"], item, [item])

    def resolve(self, ids: VisitContext | None, language: str) -> VisitScope | None:
        if ids is None:
            return None
        match = self.scopes.get((ids.zone_id, ids.topic_id, ids.item_id))
        if match is None:
            return None
        labels, chunks, anchors = match
        label = labels.get(language) or labels.get("vi") or ""
        return VisitScope(ids, label, labels.get("vi") or label, chunks, anchors)
