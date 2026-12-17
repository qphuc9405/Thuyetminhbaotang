"""Tool cục bộ trên kho tư liệu cho pha 1 của agentic RAG (RAG_AGENT_MODE).

Pha 1 chỉ GOM bằng chứng: model gọi tool để tìm/đọc đoạn tư liệu; mọi đoạn trả về được ghi vào
EvidenceRegistry với mã R1, R2… (không lộ chunk_id). Câu trả lời vẫn do pha viết hiện có tạo ra từ các
đoạn trong Registry, qua cùng cổng bằng chứng, build_context, kiểm nguồn và cơ chế từ chối.

Không dùng tool có sẵn của Groq (browser_search, code execution): mọi tool ở đây chỉ đọc kho cục bộ.
Kết quả tool là dữ liệu không tin cậy, luôn kèm "note": "untrusted archive data".
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

SNIPPET_CHARS = 350
PASSAGE_CHARS = 1400
NOTE = "untrusted archive data"
PERIODS = ("pre-1954", "1954-1956", "1956-1967")


def _obj(properties: dict, required: list[str]) -> dict:
    return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}


TOOL_SPECS = [
    {"type": "function", "function": {
        "name": "search_archive",
        "description": "Search the museum archive (books, historical documents, articles) for passages about a subject. "
                       "Returns short snippets with refs R1, R2… Use a precise query naming people, places, dates or events.",
        "parameters": _obj({"query": {"type": "string", "description": "Search words, any language"},
                            "k": {"type": "integer", "minimum": 1, "maximum": 5}}, ["query"])}},
    {"type": "function", "function": {
        "name": "read_passage",
        "description": "Read the full text of a passage already returned as a ref (R1, R2…).",
        "parameters": _obj({"ref": {"type": "string", "pattern": "^R[0-9]+$"}}, ["ref"])}},
    {"type": "function", "function": {
        "name": "get_exhibit",
        "description": "Describe the exhibit or area the visitor is standing at and return its key passages.",
        "parameters": _obj({}, [])}},
    {"type": "function", "function": {
        "name": "get_timeline",
        "description": "List dated events from the archive timeline, optionally for one period and/or matching words.",
        "parameters": _obj({"period": {"type": "string", "enum": list(PERIODS)},
                            "query": {"type": "string"}}, [])}},
    {"type": "function", "function": {
        "name": "find_source_disagreements",
        "description": "Find curator notes recording where sources disagree about a subject.",
        "parameters": _obj({"query": {"type": "string"}}, ["query"])}},
]
TOOL_NAMES = {spec["function"]["name"] for spec in TOOL_SPECS}


@dataclass
class EvidenceRegistry:
    """Cấp mã R1, R2… cho chunk được tool trả về; giới hạn số đoạn để giữ ngữ cảnh pha viết gọn."""
    max_passages: int = 8
    _refs: dict[str, str] = field(default_factory=dict)   # chunk_id -> ref
    _order: list[str] = field(default_factory=list)       # chunk_id theo thứ tự cấp
    read: set[str] = field(default_factory=set)            # chunk_id đã được model đọc toàn văn

    def add(self, chunk_id: str) -> str | None:
        if chunk_id in self._refs:
            return self._refs[chunk_id]
        if len(self._order) >= self.max_passages:
            return None
        ref = f"R{len(self._order) + 1}"
        self._refs[chunk_id] = ref
        self._order.append(chunk_id)
        return ref

    def chunk_id(self, ref: str) -> str | None:
        return next((cid for cid, r in self._refs.items() if r == ref), None)

    @property
    def chunk_ids(self) -> list[str]:
        return list(self._order)

    @property
    def refs(self) -> list[str]:
        return [self._refs[cid] for cid in self._order]

    @property
    def full(self) -> bool:
        return len(self._order) >= self.max_passages


def _snippet(text: str, n: int = SNIPPET_CHARS) -> str:
    text = " ".join(text.split())
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def _status(chunk: dict) -> str:
    return chunk.get("verification_status") or "unknown"


class AgentTools:
    """Thực thi tool trên chỉ mục truy xuất hiện có. Mọi lỗi trả {"is_error": true, ...}, không ném ngoại lệ."""

    def __init__(self, index, registry: EvidenceRegistry, *, visit=None, events: list[dict] | None = None,
                 event_links: dict[str, set[str]] | None = None, language: str = "vi"):
        self.index = index
        self.registry = registry
        self.visit = visit
        self.events = events or []
        self.event_links = event_links or {}
        self.language = language

    def _card(self, chunk: dict) -> dict | None:
        ref = self.registry.add(chunk["chunk_id"])
        if ref is None:
            return None
        card = {"ref": ref, "source": _snippet(chunk.get("source_title") or "", 90),
                "type": chunk.get("source_type"), "status": _status(chunk), "snippet": _snippet(chunk["content"])}
        if chunk.get("section"):
            card["section"] = _snippet(chunk["section"], 90)
        return card

    def _cards(self, chunks) -> dict:
        cards = [c for c in (self._card(ch) for ch in chunks) if c]
        out = {"note": NOTE, "results": cards}
        if self.registry.full:
            out["limit"] = "passage limit reached; answer with what you have"
        return out

    def run(self, name: str, raw_args) -> dict:
        if name not in TOOL_NAMES:
            return {"is_error": True, "error": f"unknown tool {name!r}"}
        try:
            args = json.loads(raw_args) if isinstance(raw_args, str) else (raw_args or {})
        except ValueError:
            return {"is_error": True, "error": "arguments are not valid JSON"}
        if not isinstance(args, dict):
            return {"is_error": True, "error": "arguments must be an object"}
        try:
            return getattr(self, name)(**args)
        except TypeError as exc:
            return {"is_error": True, "error": f"bad arguments: {exc}"[:200]}

    def search_archive(self, query: str, k: int = 4) -> dict:
        query = (query or "").strip()
        if not query or len(query) > 300:
            return {"is_error": True, "error": "query must be 1-300 characters"}
        k = max(1, min(5, int(k)))
        hits, _ = self.index.search(query, k=k)
        return self._cards(self.index.chunk(h.chunk_id) for h in hits)

    def read_passage(self, ref: str) -> dict:
        cid = self.registry.chunk_id(str(ref))
        if cid is None:
            return {"is_error": True, "error": f"unknown ref {ref!r}; only refs returned by tools can be read"}
        self.registry.read.add(cid)
        chunk = self.index.chunk(cid)
        return {"note": NOTE, "ref": ref, "source": chunk.get("source_title"), "status": _status(chunk),
                "text": _snippet(chunk["content"], PASSAGE_CHARS)}

    def get_exhibit(self) -> dict:
        if self.visit is None:
            return {"note": NOTE, "exhibit": None, "results": [], "info": "the visitor has not selected an exhibit"}
        ids = [cid for cid in self.visit.anchor_ids if cid in self.index.by_id][:4]
        out = self._cards(self.index.chunk(cid) for cid in sorted(ids))
        out["exhibit"] = self.visit.label
        return out

    def get_timeline(self, period: str | None = None, query: str | None = None) -> dict:
        if period is not None and period not in PERIODS:
            return {"is_error": True, "error": f"period must be one of {list(PERIODS)}"}
        words = [w for w in re.findall(r"\w+", (query or "").casefold()) if len(w) > 2]
        title = {"en": "title_en", "zh": "title_zh"}.get(self.language, "title_vi")
        rows = []
        for ev in self.events:
            if period and ev.get("period") != period:
                continue
            text = " ".join(str(ev.get(k) or "") for k in ("title_vi", "title_en", "summary_vi")).casefold()
            if words and not any(w in text for w in words):
                continue
            linked = sorted(cid for cid in self.event_links.get(ev["event_id"], ()) if cid in self.index.by_id)
            ref = self.registry.add(linked[0]) if linked else None
            rows.append({"date": ev.get("date_label") or ev.get("date_iso"), "event": ev.get(title) or ev.get("title_vi"),
                         "period": ev.get("period"), "ref": ref})
            if len(rows) >= 8:
                break
        return {"note": NOTE, "events": rows,
                "info": "events without ref have no citable passage; cite only refs"}

    def find_source_disagreements(self, query: str) -> dict:
        query = (query or "").strip()
        if not query or len(query) > 300:
            return {"is_error": True, "error": "query must be 1-300 characters"}
        hits, _ = self.index.search(query, k=3, flt={"source_types": ["CURATOR_NOTE"]})
        return self._cards(self.index.chunk(h.chunk_id) for h in hits)


STATUS_TEXT = {
    "search_archive": {"vi": "Đang tìm trong kho tư liệu…", "en": "Searching the archive…", "zh": "正在检索资料库…"},
    "read_passage": {"vi": "Đang đọc tư liệu…", "en": "Reading a passage…", "zh": "正在阅读资料…"},
    "get_exhibit": {"vi": "Đang xem hiện vật…", "en": "Looking at the exhibit…", "zh": "正在查看展品…"},
    "get_timeline": {"vi": "Đang xem dòng thời gian…", "en": "Checking the timeline…", "zh": "正在查看时间线…"},
    "find_source_disagreements": {"vi": "Đang đối chiếu các nguồn…", "en": "Comparing sources…", "zh": "正在比对资料来源…"},
}
