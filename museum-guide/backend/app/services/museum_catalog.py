"""Danh mục bảo tàng cho agent: bảo tàng có những khu, chủ đề, hiện vật, câu chuyện nào và kho có bao nhiêu
đoạn tư liệu làm căn cứ cho từng mục.

Dựng tự động lúc khởi động từ `zones.json` (nội dung trưng bày) và các phạm vi bằng chứng mà `ContextManager`
đã nối sẵn từ mỗi mục tới các đoạn tư liệu (chunk) trong SQLite. Không có dữ kiện nào được viết tay ở đây:
kho thêm mục hay thêm đoạn thì bản đồ tự đổi theo.

Hai cách dùng:
- `manifest()`: bản đồ ngắn (vài trăm dòng chữ) đặt vào prompt để agent biết bảo tàng có gì TRƯỚC khi tra.
- `match()`: so khớp câu hỏi với tên mục bằng code (không tốn lượt gọi LLM), gợi ý mục có khả năng liên quan.

Lời giới thiệu (summary) của mỗi mục chỉ để agent định hướng, KHÔNG phải bằng chứng: câu trả lời chỉ được dẫn
các đoạn tư liệu do tool trả về.
"""
from __future__ import annotations

import json
import logging
import math
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from .text_utils import fold, tokenize

log = logging.getLogger(__name__)

LANGS = ("vi", "en", "zh")
# Tên khu chỉ có tiếng Việt trong zones.json (bridge, flag): bản dịch hiển thị cho agent.
ZONE_NAMES = {
    "bridge": {"vi": "Cầu Hiền Lương", "en": "Hien Luong Bridge", "zh": "贤良桥"},
    "flag": {"vi": "Kỳ đài Hiền Lương", "en": "Hien Luong Flag Tower", "zh": "贤良旗台"},
    "museum": {"vi": "Nhà trưng bày Vĩ tuyến 17", "en": "17th Parallel Exhibition Hall", "zh": "十七度线展馆"},
}
KIND_LABEL = {"zone": "khu", "story": "câu chuyện", "topic": "chủ đề", "item": "hiện vật", "intro": "gian", "event": "sự kiện"}
# Thông tin không bao giờ có trong kho tư liệu lịch sử (dữ liệu vận hành, thay đổi theo ngày).
NOT_IN_ARCHIVE = ("giờ mở cửa hôm nay", "giá vé và khuyến mãi", "thời tiết", "số khách đang tham quan",
                  "đường đi, gửi xe, ăn uống", "tin tức sau ngày nhập kho")
# Từ quá chung, không giúp phân biệt mục nào với mục nào.
_WEAK = {"cau", "hien", "luong", "song", "ben", "hai", "nam", "bac", "bo", "co", "nha", "cua", "va", "la", "nhung",
         "mot", "cac", "trong", "tren", "duoc", "khong", "the", "and", "of", "in", "on", "nay", "do", "ve", "voi",
         "gioi", "tuyen", "vi", "17", "1954", "1967", "hien vat", "chu", "de", "khu", "gian", "bao", "tang", "o",
         "gi", "nao", "sao", "dau", "ai", "khi", "bao", "nhieu", "what", "where", "how", "why", "who", "is", "was",
         "the", "a", "to", "for", "about", "this", "that", "there", "museum", "exhibit", "story",
         # đơn vị đo và từ hỏi số lượng: trùng chúng không cho biết câu hỏi nói về mục nào
         "met", "vuong", "m2", "km", "cao", "rong", "dai", "ngay", "thang", "lan", "so", "chiec", "cay",
         "nguoi", "dung", "xay", "lai", "ra", "di", "den", "tu", "thi", "hay", "phai", "hai bo",
         "tall", "wide", "long", "high", "year", "when", "did", "do", "does", "many", "much"}
_CJK = re.compile(r"[\u3400-\u9fff]")
# Tên gọi khác có trong chính kho tư liệu: sách "Đôi bờ giới tuyến" ghi "mẹ Ngô Thị Diệm" và chú thích rằng các
# công trình trước (và báo QĐND, TTXVN) viết "Nguyễn Thị Diệm"; "DMZ" là tên tiếng Anh của khu phi quân sự.
NAME_VARIANTS = {"nguyen thi diem": "ngo thi diem", "ba diem": "me diem", "dmz": "khu phi quan su",
                 "demilitarized zone": "khu phi quan su",
                 # Khách hỏi theo nhóm người; trong lời trưng bày phụ nữ được gọi là "mẹ", "chị", "o".
                 "phu nu": "me va co me diem nu", "nguoi me": "me va co me diem", "women": "me va co me diem nu",
                 "woman": "me va co me diem nu"}
# Thứ tự các khu trên trang chủ ("Hành trình tham quan", frontend/src/data.ts).
ZONE_ORDER = ("bridge", "museum", "flag", "monument", "union", "donbienphong")


@dataclass
class Entry:
    key: str                     # "museum/topic-2/choi-loa", "bridge/cau-hai-mau", "flag", ...
    zone: str
    topic: str | None
    item: str | None
    kind: str                    # zone | story | topic | item | intro
    title: dict[str, str]
    period: str | None = None
    summary: dict[str, str] = field(default_factory=dict)   # định hướng, không phải bằng chứng
    image_ids: tuple[str, ...] = ()
    evidence: int = 0            # số đoạn tư liệu nối thẳng với mục (anchor)
    number: int | None = None    # số thứ tự chủ đề (Chủ đề 1..4)
    short: dict[str, str] = field(default_factory=dict)   # tên ngắn của chủ đề ("Đầu cầu Vĩnh Linh")
    full_text: str = ""          # toàn bộ lời trưng bày tiếng Việt (chỉ dùng để so khớp, không hiển thị)
    _title_tokens: frozenset = frozenset()
    _body_tokens: frozenset = frozenset()
    _full_tokens: frozenset = frozenset()   # từ chỉ có ở các đoạn sau: tính nhẹ (vd. "O Nhạn" ở đoạn 2)
    _zh: str = ""

    def name(self, lang: str) -> str:
        return self.title.get(lang) or self.title.get("vi") or self.key

    @property
    def ids(self) -> tuple[str, str | None, str | None]:
        return self.zone, self.topic, self.item


def _i18n(value, default: str = "") -> dict[str, str]:
    if isinstance(value, dict):
        return {k: str(v) for k, v in value.items() if v}
    return {"vi": str(value)} if value else ({"vi": default} if default else {})


def _first_paragraph(node: dict) -> dict[str, str]:
    for key in ("paragraphs", "body", "teaser", "lead", "intro", "summary_i18n"):
        value = node.get(key)
        if isinstance(value, dict):
            out = {}
            for lang in LANGS:
                text = value.get(lang)
                if isinstance(text, list):
                    text = text[0] if text else ""
                if text:
                    out[lang] = " ".join(str(text).split())
            if out:
                return out
        if isinstance(value, list) and value and isinstance(value[0], str):
            return {"vi": " ".join(value[0].split())}
    return {}


def with_variants(text: str) -> str:
    """Thêm tên gọi khác vào câu hỏi (đã bỏ dấu) để so khớp: "Nguyễn Thị Diệm" khớp cả mục "Mẹ Diệm"."""
    folded = fold(text)
    extra = [alt for name, alt in NAME_VARIANTS.items() if re.search(rf"\b{re.escape(name)}\b", folded)]
    return " ".join([folded, *extra])


def _all_text(node: dict) -> str:
    """Toàn bộ lời trưng bày tiếng Việt của một mục (mọi đoạn), để so khớp tên người/sự việc ở đoạn sau."""
    parts = []
    for key in ("paragraphs", "body", "teaser", "lead", "intro"):
        value = node.get(key)
        if isinstance(value, dict):
            value = value.get("vi")
        if isinstance(value, list):
            parts += [str(v) for v in value if isinstance(v, str)]
        elif isinstance(value, str):
            parts.append(value)
    return " ".join(parts)


def _tokens(text: str) -> frozenset:
    toks = [t for t in tokenize(fold(text)) if t not in _WEAK and len(t) > 1]
    return frozenset(toks) | frozenset(f"{a} {b}" for a, b in zip(toks, toks[1:]))


def _short(text: str, n: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= n else text[: n - 1].rstrip(" ,;:") + "…"


class MuseumCatalog:
    """Mục lục bảo tàng nối với phạm vi bằng chứng của ContextManager."""

    def __init__(self, zones_path: Path, visits=None, *, chunks: list[dict] | None = None,
                 images: dict[str, dict] | None = None, events: list[dict] | None = None):
        self.visits = visits
        self.entries: list[Entry] = []
        self.by_key: dict[str, Entry] = {}
        self.chunks = chunks or []
        self.images = images or {}
        self.events = events or []
        try:
            zones = json.loads(Path(zones_path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            log.warning("Không đọc được zones.json: agent chạy không có danh mục bảo tàng.")
            zones = {}
        if isinstance(zones, dict):
            self._build(zones)
        self._index()

    # ---- dựng danh mục
    def _add(self, entry: Entry, node: dict | None = None) -> None:
        if entry.key in self.by_key:
            return
        if node is not None:
            entry.full_text = _all_text(node)
        if self.visits is not None and self.visits.has_scope(*entry.ids):
            _, _, anchors = self.visits.scopes[entry.ids]
            entry.evidence = len(anchors)
        self.entries.append(entry)
        self.by_key[entry.key] = entry

    def _build(self, zones: dict) -> None:
        for zone_id, zone in zones.items():
            title = _i18n(zone.get("title_i18n")) or ZONE_NAMES.get(zone_id) or _i18n(zone.get("title"), zone_id)
            images = [im.get("image_id") for im in zone.get("images", []) if isinstance(im, dict)]
            images += list(zone.get("image_ids") or [])
            self._add(Entry(zone_id, zone_id, None, None, "zone", title, None,
                            _i18n(zone.get("subtitle_i18n")) or _first_paragraph(zone), tuple(i for i in images if i)))
            for story in zone.get("stories", []):
                self._add(Entry(f"{zone_id}/{story['id']}", zone_id, None, story["id"], "story", _i18n(story.get("title")),
                                story.get("period"), _first_paragraph(story), tuple(story.get("image_ids") or ())), story)
            hall = zone.get("topics") if zone_id == "museum" else None
            if isinstance(hall, dict):
                intro = hall.get("intro") or {}
                if intro.get("id"):
                    self._add(Entry(f"museum/{intro['id']}", zone_id, None, intro["id"], "intro", _i18n(intro.get("label")),
                                    None, _first_paragraph(intro),
                                    tuple(im.get("image_id") for im in intro.get("images", []) if isinstance(im, dict))))
                for topic in hall.get("topics", []):
                    overview = topic.get("overview") or {}
                    self._add(Entry(f"museum/{topic['id']}", zone_id, topic["id"], None, "topic", _i18n(topic.get("title")),
                                    _period(_i18n(topic.get("subtitle")).get("vi", "")),
                                    _i18n(topic.get("subtitle")) or _first_paragraph(overview),
                                    number=topic.get("no"), short=_i18n(topic.get("short"))))
                    for item in topic.get("items", []):
                        self._add(Entry(f"museum/{topic['id']}/{item['id']}", zone_id, topic["id"], item["id"], "item",
                                        _i18n(item.get("label")), None, _first_paragraph(item),
                                        tuple(im.get("image_id") for im in item.get("images", []) if isinstance(im, dict))), item)

    def _index(self) -> None:
        for e in self.entries:
            titles = " ".join(e.title.get(lang, "") for lang in ("vi", "en"))
            e._title_tokens = _tokens(titles)
            e._body_tokens = _tokens(" ".join(e.summary.get(lang, "") for lang in ("vi", "en")))
            e._full_tokens = _tokens(e.full_text) - e._body_tokens - e._title_tokens
            e._zh = (e.title.get("zh", "") + e.summary.get("zh", ""))
        # Độ hiếm của từ trong danh mục: từ xuất hiện ở nhiều mục ("cây", "dựng", "người") gần như không có trọng số.
        n = max(1, len(self.entries))
        df = Counter(t for e in self.entries for t in (e._title_tokens | e._body_tokens))
        self._idf = {t: max(0.0, math.log(n / c)) for t, c in df.items()}

    # ---- tra cứu
    def get(self, key: str | None) -> Entry | None:
        """Nhận khoá đầy đủ ("museum/topic-2/choi-loa") hoặc mã ngắn duy nhất ("choi-loa")."""
        if not key:
            return None
        key = str(key).strip().strip("/")
        if key in self.by_key:
            return self.by_key[key]
        tail = [e for e in self.entries if e.key.endswith("/" + key)]
        return tail[0] if len(tail) == 1 else None

    def for_visit(self, ids) -> Entry | None:
        if ids is None:
            return None
        key = "/".join(p for p in (ids.zone_id, ids.topic_id, ids.item_id) if p)
        return self.by_key.get(key) or self.get(ids.item_id) or self.by_key.get(ids.zone_id)

    def scope(self, entry: Entry) -> tuple[frozenset[str], frozenset[str]]:
        """(đoạn liên quan, đoạn nối thẳng) của một mục."""
        if self.visits is None or not self.visits.has_scope(*entry.ids):
            return frozenset(), frozenset()
        _, related, anchors = self.visits.scopes[entry.ids]
        return related, anchors

    def match(self, question: str, k: int = 4, min_score: float = 2.0) -> list[tuple[Entry, float]]:
        """Mục có tên/giới thiệu trùng từ HIẾM với câu hỏi. Trùng ở tên nặng gấp ba trùng ở phần giới thiệu;
        cụm hai từ liền nhau nặng hơn từ đơn. Điểm ~3 = một từ hiếm trùng tên mục."""
        q = _tokens(with_variants(question))
        zh = "".join(_CJK.findall(question))
        zh_pairs = {zh[i:i + 2] for i in range(len(zh) - 1)}
        idf = getattr(self, "_idf", {})
        top = max(idf.values(), default=1.0) or 1.0

        def weight(tokens) -> float:
            return sum((1.5 if " " in t else 1.0) * idf.get(t, 0.0) / top for t in tokens)

        scored = []
        for e in self.entries:
            score = (3.0 * 3 * weight(q & e._title_tokens) + 3 * weight(q & (e._body_tokens - e._title_tokens))
                     + 1.0 * weight(q & e._full_tokens))
            # Tiếng Trung không tách từ: cặp hai chữ trùng TÊN mục (vd. 喇叭 trong 斗喇叭) mạnh như một từ hiếm.
            zh_title = e.title.get("zh", "")
            score += sum(6.0 if p in zh_title else 2.0 for p in zh_pairs if p in e._zh)
            if e.evidence == 0:
                score *= 0.5          # mục chưa có tư liệu: vẫn gợi ý nhưng đứng sau
            if score >= min_score:
                scored.append((e, round(score, 2)))
        scored.sort(key=lambda pair: (-pair[1], -pair[0].key.count("/")))
        return scored[:k]

    def title_score(self, question: str, entry: Entry) -> float:
        """Phần điểm do trùng với TÊN mục (không tính phần giới thiệu): dùng để quyết định có gọi agent không."""
        idf = getattr(self, "_idf", {})
        top = max(idf.values(), default=1.0) or 1.0
        shared = _tokens(with_variants(question)) & entry._title_tokens
        zh = "".join(_CJK.findall(question))
        zh_title = entry.title.get("zh", "")
        zh_hits = sum(1 for i in range(len(zh) - 1) if zh[i:i + 2] in zh_title)
        return 9.0 * sum((1.5 if " " in t else 1.0) * idf.get(t, 0.0) / top for t in shared) + 4.0 * zh_hits

    # ---- điều hướng
    def parent(self, entry: Entry) -> Entry | None:
        if "/" not in entry.key:
            return None
        return self.by_key.get(entry.key.rsplit("/", 1)[0])

    def label(self, entry: Entry, lang: str) -> str:
        """Tên hiển thị; chủ đề có số thứ tự: "Chủ đề 2 – Đầu cầu Vĩnh Linh"."""
        if entry.kind == "topic" and entry.number:
            word = {"vi": "Chủ đề", "en": "Topic", "zh": "主题"}[lang]
            sep = "：" if lang == "zh" else " – "
            return f"{word} {entry.number}{sep}{entry.short.get(lang) or entry.short.get('vi') or entry.name(lang)}"
        return entry.name(lang)

    def where(self, entry: Entry, lang: str) -> str:
        """Vị trí trong bảo tàng: "Nhà trưng bày Vĩ tuyến 17 › Chủ đề 2 – Đầu cầu Vĩnh Linh"."""
        chain, node = [], self.parent(entry)
        while node is not None:
            chain.append(self.label(node, lang))
            node = self.parent(node)
        return " › ".join(reversed(chain)) if chain else self.label(entry, lang)

    @staticmethod
    def href(entry: Entry) -> str:
        """Địa chỉ trong frontend: #museum/topic-2/choi-loa, #museum/gioi-thieu, #bridge/doi-bo, #flag."""
        if entry.zone == "museum":
            if entry.kind == "intro":
                return "#museum/gioi-thieu"
            if entry.topic:
                return f"#museum/{entry.topic}" + (f"/{entry.item}" if entry.item else "")
            return "#museum"
        if entry.kind == "story" and entry.item:
            return f"#{entry.zone}/{entry.item}"
        return f"#{entry.zone}"

    def nav(self, entry: Entry, lang: str) -> dict:
        return {"key": entry.key, "kind": entry.kind, "label": self.label(entry, lang),
                "where": self.where(entry, lang) if "/" in entry.key else "", "href": self.href(entry)}

    def related(self, entry: Entry, min_jaccard: float = 0.6) -> list[Entry]:
        """Mục kể CÙNG câu chuyện ở nơi khác: phần lớn đoạn tư liệu nối thẳng trùng nhau
        (vd. "Mẹ Diệm và những lá cờ rách" ở Kỳ đài và "Mẹ Vĩnh Linh vá cờ" ở Nhà trưng bày, chung 7/7 đoạn)."""
        if entry.kind not in ("story", "item"):
            return []
        mine = self.scope(entry)[1]
        out = []
        for other in self.entries:
            if other is entry or other.kind not in ("story", "item"):
                continue
            theirs = self.scope(other)[1]
            if min(len(mine), len(theirs)) < 3:
                continue
            share = len(mine & theirs) / len(mine | theirs)
            if share >= min_jaccard:
                out.append((share, other))
        return [e for _, e in sorted(out, key=lambda p: -p[0])]

    def zones(self) -> list[Entry]:
        found = {e.zone: e for e in self.entries if e.kind == "zone"}
        return [found[z] for z in ZONE_ORDER if z in found] + [e for z, e in found.items() if z not in ZONE_ORDER]

    def children(self, entry: Entry) -> list[Entry]:
        depth = entry.key.count("/") + 1
        return [e for e in self.entries if e.key.startswith(entry.key + "/") and e.key.count("/") == depth]

    # ---- bản đồ cho prompt
    def inventory(self) -> dict:
        types = Counter(c.get("source_type") for c in self.chunks if not str(c.get("chunk_id", "")).startswith("IMAGE-CARD"))
        sources = Counter((c.get("source_id"), c.get("source_title")) for c in self.chunks)
        kinds = Counter(im.get("kind") for im in self.images.values())
        years = sorted(int(y) for e in self.events for y in re.findall(r"\b(1[89]\d\d|20\d\d)\b", str(e.get("date_iso") or "")))
        return {"passages": sum(types.values()), "by_type": dict(types), "sources": len(sources),
                "main_sources": [title for (_, title), _ in sources.most_common(4) if title],
                "images": len(self.images), "images_by_kind": dict(kinds), "events": len(self.events),
                "event_years": (years[0], years[-1]) if years else None}

    def manifest(self, lang: str = "vi", here=None) -> str:
        """Bản đồ bảo tàng dạng cây, mỗi dòng: khoá · loại · tên [· thời kỳ] · số đoạn tư liệu."""
        here_entry = self.for_visit(here) if here is not None else None
        inv = self.inventory()
        lines = ["MUSEUM MAP (what this museum and its archive contain; keys are used with get_exhibit)"]
        if here_entry:
            lines.append(f"VISITOR IS AT: {here_entry.key} · {here_entry.name(lang)}")
        for zone in [e for e in self.entries if e.kind == "zone"]:
            lines.append(self._line(zone, lang, 0))
            for child in self.children(zone):
                lines.append(self._line(child, lang, 1))
                for grand in self.children(child):
                    lines.append(self._line(grand, lang, 2))
        types = ", ".join(f"{n} {t}" for t, n in sorted(inv["by_type"].items(), key=lambda p: -p[1]))
        lines.append(f"ARCHIVE: {inv['passages']} passages ({types}) from {inv['sources']} sources; "
                     f"main: {'; '.join(_short(t, 60) for t in inv['main_sources'])}.")
        if inv["images"]:
            kinds = ", ".join(f"{n} {k}" for k, n in sorted(inv["images_by_kind"].items(), key=lambda p: -p[1]) if k)
            lines.append(f"IMAGES: {inv['images']} ({kinds}); images are attached automatically to the passages you collect.")
        if inv["events"]:
            span = f" ({inv['event_years'][0]}–{inv['event_years'][1]})" if inv["event_years"] else ""
            lines.append(f"TIMELINE: {inv['events']} dated events{span}, periods pre-1954, 1954-1956, 1956-1967 (get_timeline).")
        lines.append("NOT IN THE ARCHIVE: " + "; ".join(NOT_IN_ARCHIVE) + ".")
        lines.append("[0 passages] = the exhibit exists but the archive has no citable passage for it yet.")
        return "\n".join(lines)

    def _line(self, e: Entry, lang: str, depth: int) -> str:
        parts = [e.key, KIND_LABEL.get(e.kind, e.kind), _short(e.name(lang), 70)]
        if lang != "vi" and e.title.get("vi") and e.title.get("vi") != e.name(lang):
            parts.append(_short(e.title["vi"], 50))
        if e.period:
            parts.append(e.period)
        parts.append(f"[{e.evidence} passages]")
        return "  " * depth + "- " + " · ".join(parts)


def _period(text: str) -> str | None:
    found = re.search(r"\((\d{4}(?:\s*[–-]\s*\d{4})?)\)", text or "")
    return found[1] if found else None
