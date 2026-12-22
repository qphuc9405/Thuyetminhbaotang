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


# Năm tool, mỗi tool đúng một việc; mô tả nói rõ KHI NÀO dùng để model không chọn nhầm.
TOOL_SPECS = [
    {"type": "function", "function": {
        "name": "get_exhibit",
        "description": "FIRST CHOICE when the question is about something listed in the MUSEUM MAP (a zone, story, topic or "
                       "exhibit), or about where the visitor stands ('this', 'here'). Opens that map entry: its sub-entries "
                       "and its own archive passages (refs R1, R2…). Omit `exhibit` for the visitor's current location.",
        "parameters": _obj({"exhibit": {"type": "string", "description": "A key from the MUSEUM MAP, e.g. museum/topic-2/choi-loa"},
                            "focus": {"type": "string", "description": "What to look for inside this entry, in Vietnamese"}},
                           [])}},
    {"type": "function", "function": {
        "name": "search_archive",
        "description": "Free search of the whole archive when no MUSEUM MAP entry fits, or to find one missing fact. "
                       "Write the query in Vietnamese with names, places, years. Optionally limit it to one map entry.",
        "parameters": _obj({"query": {"type": "string", "description": "Search words, preferably Vietnamese"},
                            "exhibit": {"type": "string", "description": "Optional MUSEUM MAP key to search inside"},
                            "k": {"type": "integer", "minimum": 1, "maximum": 5}}, ["query"])}},
    {"type": "function", "function": {
        "name": "read_passage",
        "description": "Read the full text of a ref (R1, R2…) when its snippet is cut off before the fact you need.",
        "parameters": _obj({"ref": {"type": "string", "pattern": "^R[0-9]+$"}}, ["ref"])}},
    {"type": "function", "function": {
        "name": "get_timeline",
        "description": "Use for 'when', 'in what order', 'what happened in year X' questions: dated events, optionally "
                       "for one period and/or matching words.",
        "parameters": _obj({"period": {"type": "string", "enum": list(PERIODS)},
                            "query": {"type": "string"}}, [])}},
    {"type": "function", "function": {
        "name": "find_source_disagreements",
        "description": "Use when figures or dates may differ between sources (heights, sizes, dates): returns curator "
                       "notes that compare sources.",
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
                 event_links: dict[str, set[str]] | None = None, language: str = "vi", catalog=None,
                 question: str = ""):
        self.index = index
        self.registry = registry
        self.visit = visit
        self.events = events or []
        self.event_links = event_links or {}
        self.language = language
        self.catalog = catalog          # MuseumCatalog: cho phép get_exhibit mở mọi mục trên bản đồ
        self.question = question        # xếp hạng đoạn trong một mục khi model không nêu focus
        self.opened: list[str] = []     # khoá các mục đã mở (để kiểm chéo khi cứu câu bị cổng chặn)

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

    def _entry(self, key):
        if self.catalog is None:
            return None, {"is_error": True, "error": "the museum map is not available; use search_archive"}
        entry = self.catalog.get(key)
        if entry is None:
            close = [e.key for e, _ in self.catalog.match(str(key), k=3, min_score=1.0)]
            return None, {"is_error": True, "error": f"unknown exhibit key {str(key)[:80]!r}; copy a key from the MUSEUM MAP",
                          "closest_keys": close}
        return entry, None

    def search_archive(self, query: str, k: int = 4, exhibit: str | None = None) -> dict:
        query = (query or "").strip()
        if not query or len(query) > 300:
            return {"is_error": True, "error": "query must be 1-300 characters"}
        k = max(1, min(5, int(k)))
        restrict = None
        if exhibit:
            entry, error = self._entry(exhibit)
            if error:
                return error
            related, anchors = self.catalog.scope(entry)
            restrict = (related | anchors) & self.index.by_id.keys() or None
        hits, _ = self.index.search(query, k=k, restrict_ids=frozenset(restrict) if restrict else None)
        out = self._cards(self.index.chunk(h.chunk_id) for h in hits)
        if not out["results"] and not self.registry.full:
            out["info"] = "no passage found; try other Vietnamese words or another map entry"
        return out

    def read_passage(self, ref: str) -> dict:
        cid = self.registry.chunk_id(str(ref))
        if cid is None:
            return {"is_error": True, "error": f"unknown ref {ref!r}; only refs returned by tools can be read"}
        self.registry.read.add(cid)
        chunk = self.index.chunk(cid)
        return {"note": NOTE, "ref": ref, "source": chunk.get("source_title"), "status": _status(chunk),
                "text": _snippet(chunk["content"], PASSAGE_CHARS)}

    def get_exhibit(self, exhibit: str | None = None, focus: str | None = None) -> dict:
        if exhibit is None and self.catalog is not None and self.visit is not None:
            entry = self.catalog.for_visit(self.visit.ids)
            exhibit = entry.key if entry else None
        if exhibit is None:
            if self.visit is None:
                return {"note": NOTE, "exhibit": None, "results": [],
                        "info": "the visitor has not selected an exhibit; pass a key from the MUSEUM MAP"}
            # Không có bản đồ: giữ cách cũ (đoạn nối thẳng của nơi khách đang đứng).
            ids = [cid for cid in self.visit.anchor_ids if cid in self.index.by_id][:4]
            out = self._cards(self.index.chunk(cid) for cid in sorted(ids))
            out["exhibit"] = self.visit.label
            return out
        entry, error = self._entry(exhibit)
        if error:
            return error
        if entry.key not in self.opened:
            self.opened.append(entry.key)
        related, anchors = self.catalog.scope(entry)
        anchors = frozenset(anchors & self.index.by_id.keys())
        query = " ".join(((focus or "").strip()[:200], self.question[:300])).strip() or entry.name("vi")
        chosen = []
        if anchors:
            hits, _ = self.index.search(query, k=4, restrict_ids=anchors)
            chosen = [h.chunk_id for h in hits]
            # Câu hỏi không trùng từ nào với mục: vẫn trả các đoạn đầu của mục để model đọc.
            chosen += [cid for cid in sorted(anchors) if cid not in chosen][: max(0, 3 - len(chosen))]
        out = self._cards(self.index.chunk(cid) for cid in chosen[:4])
        lang = self.language
        out.update(exhibit=entry.key, kind=entry.kind, title=entry.name(lang), period=entry.period,
                   orientation=_snippet(entry.summary.get(lang) or entry.summary.get("vi") or "", 260),
                   orientation_note="curated introduction for orientation only; it is NOT citable evidence")
        children = self.catalog.children(entry)
        if children:
            out["contains"] = [{"key": c.key, "title": c.name(lang), "passages": c.evidence} for c in children[:12]]
        if not anchors:
            out["info"] = ("this entry exists in the museum but the archive has no citable passage for it; "
                           "try search_archive or say the archive does not cover it")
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
    "get_exhibit": {"vi": "Đang tra danh mục bảo tàng…", "en": "Checking the museum catalogue…", "zh": "正在查阅馆藏目录…"},
    "get_timeline": {"vi": "Đang xem dòng thời gian…", "en": "Checking the timeline…", "zh": "正在查看时间线…"},
    "find_source_disagreements": {"vi": "Đang đối chiếu các nguồn…", "en": "Comparing sources…", "zh": "正在比对资料来源…"},
}
