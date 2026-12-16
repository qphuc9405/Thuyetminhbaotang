"""Trả lời câu hỏi tham quan từ danh mục đang được website phục vụ."""
from __future__ import annotations

import re
from typing import TYPE_CHECKING

from .text_utils import fold

if TYPE_CHECKING:
    from .visit_context import VisitScope

_ORDER = ("bridge", "flag", "museum", "monument", "union")
_ALIASES = {
    "bridge": ("cau hien luong", "cay cau hien luong", "hien luong bridge", "贤良桥"),
    "flag": ("ky dai", "ky dai hien luong", "cot co hien luong", "flag tower", "hien luong flag tower", "旗台", "贤良旗台"),
    "museum": ("nha trung bay", "nha trung bay vi tuyen 17", "exhibition hall", "17th parallel exhibition", "展馆", "十七度线展馆"),
    "monument": ("tuong dai", "tuong dai khat vong thong nhat", "cum tuong dai khat vong thong nhat",
                 "reunification monument", "aspiration for reunification monument", "纪念碑", "渴望统一纪念碑"),
    "union": ("nha lien hop", "nha lien hiep", "joint commission house", "联合委员会会所"),
}
_ZONE_TRANSLATIONS = {
    "bridge": {"en": "Hien Luong Bridge", "zh": "贤良桥"},
    "flag": {"en": "Hien Luong Flag Tower", "zh": "贤良旗台"},
    "museum": {"en": "17th Parallel Exhibition", "zh": "十七度线展馆"},
    "monument": {"en": "Aspiration for Reunification Monument", "zh": "渴望统一纪念碑"},
    "union": {"en": "Joint Commission House", "zh": "联合委员会会所"},
}
_SITE = re.compile(
    r"(?:k?hu di tich (?:lich su )?)?(?:vi tuyen 17|doi bo hien luong(?: ben hai)?)"
    r"|k?hu di tich(?: nay)?|bao tang(?: vi tuyen 17| truc tuyen| nay)?"
    r"|(?:the )?(?:17th parallel(?: relic site| museum)?|heritage site|museum)"
    r"|(?:贤良边海遗址|十七度线遗址|十七度线博物馆|博物馆|遗址)"
)
_HERE = {"", "o day", "tai day", "noi nay", "khu nay", "here", "this area", "这里", "此处"}

# Match complete travel questions. Historical queries such as “vì sao cầu có hai màu”
# and out-of-catalogue subjects continue to the RAG pipeline.
_PATTERNS = (
    re.compile(r"^(?:(?P<subject>.+?) )?(?:co gi(?: noi bat| dang xem| de xem| dac sac)?"
               r"|co nhung gi|co the xem gi|co nhung (?:chu de|hien vat|khu|diem tham quan)(?: nao| gi)?"
               r"|co (?:may|bao nhieu) chu de|noi tieng vi (?:dieu )?gi)$"),
    re.compile(r"^(?:co gi(?: noi bat| dang xem)?|co the xem gi) (?:o|tai) (?P<subject>.+)$"),
    re.compile(r"^(?:gioi thieu|tong quan|ke tong quat)(?: cho toi)?(?: ve)? (?P<subject>.+)$"),
    re.compile(r"^(?:what can (?:i|we) see|what(?: s| is) (?:there to see|special|on display))"
               r"(?: (?:at|in|about) (?P<subject>.+)| (?P<here>here))?$"),
    re.compile(r"^(?:(?P<subject>.+?)\s*)?(?:有什么(?:亮点|可看|展品|特别之处)?|有哪些(?:主题|展品|景点)|有几个主题)$"),
)
_START = re.compile(r"(?:toi |minh )?nen bat dau tham quan tu dau|where should (?:i|we) start(?: (?:my|our) visit)?|我应该从哪里开始参观")
_ITEM_ASK = re.compile(r"hien vat|on display|展品")
_TOPIC = re.compile(r"(?:chu de|topic) ([1-4])|主题\s*([1-4])")
_COPY = {
    "vi": dict(
        site="Trên bản đồ tham quan có {count} điểm chính.",
        hall="Nhà trưng bày trên website được chia thành {count} chủ đề.",
        start="Nếu lần đầu tham quan, bạn có thể bắt đầu ở {hall} để nắm bối cảnh, rồi chọn Cầu Hiền Lương hoặc Kỳ đài.",
        zone="Ở mục {title}, bạn có thể mở các nội dung sau.",
        topic="Trong chủ đề {title}, bạn có thể mở các mục sau.",
    ),
    "en": dict(
        site="The digital tour has {count} main stops.",
        hall="The online exhibition is organized into {count} themes.",
        start="For a first visit, start at {hall} for context, then choose the bridge or the flag tower.",
        zone="Explore these entries under {title}.",
        topic="Explore these entries under {title}.",
    ),
    "zh": dict(
        site="线上参观地图有{count}个主要站点。",
        hall="线上展馆分为{count}个主题。",
        start="初次参观可先在{hall}了解背景，再前往桥梁或旗台。",
        zone="在{title}可以浏览以下内容。",
        topic="在{title}主题中可以浏览以下条目。",
    ),
}


def _normalize(message: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", fold(message)).split())


def _localized(value, lang: str):
    if isinstance(value, dict):
        return value.get(lang) or value.get("vi") or ""
    return value


def _title(node: dict, lang: str) -> str:
    value = _localized(node.get("label") or node.get("title_i18n") or node.get("title"), lang)
    return value.strip() if isinstance(value, str) else ""


def _zone_title(key: str, node: dict, lang: str) -> str:
    title = _title(node, lang)
    if lang != "vi" and title == _title(node, "vi") and _normalize(title) in _ALIASES.get(key, ()):
        return _ZONE_TRANSLATIONS[key].get(lang, title)
    return title


def _names(nodes, lang: str, limit: int | None = None) -> list[str]:
    names = list(dict.fromkeys(_title(node, lang) for node in nodes))
    return [name for name in names if name][:limit]


def _one_paragraph(zone: dict, lang: str) -> str:
    paragraphs = _localized(zone.get("paragraphs_i18n") or zone.get("paragraphs"), lang)
    if not isinstance(paragraphs, list) or not paragraphs or not isinstance(paragraphs[0], str):
        return ""
    paragraph = re.sub(r"\[(?:S|I)\d+\]", "", paragraphs[0]).strip()
    if len(paragraph) <= 280:
        return paragraph
    boundary = max(paragraph.rfind(mark, 0, 280) for mark in (". ", "。", "! ", "? "))
    return paragraph[:boundary + 1] if boundary > 40 else ""


def _identify(zones: dict, subject: str, visit: VisitScope | None) -> tuple[str, str | None] | None:
    if _SITE.fullmatch(subject):
        return "site", None
    if subject in _HERE:
        if visit and visit.ids.zone_id in zones:
            if visit.ids.item_id:
                return None
            return visit.ids.zone_id, visit.ids.topic_id
        return "site", None
    for key, aliases in _ALIASES.items():
        if key not in zones:
            continue
        titles = {_normalize(_zone_title(key, zones[key], lang)) for lang in _COPY}
        if subject in aliases or subject in titles - {""}:
            return key, None
    if "museum" in zones:
        number = _TOPIC.fullmatch(subject)
        for position, topic in enumerate(zones["museum"].get("topics", {}).get("topics", []), 1):
            titles = {_normalize(_title(topic, lang)) for lang in _COPY}
            if subject in titles - {""} or (number and int(number.group(1) or number.group(2)) == position):
                return "museum", topic["id"]
    return None


def _bullets(names: list[str]) -> str:
    return "\n".join(f"- {name}" for name in names if name)


def catalogue_answer(zones: dict, message: str, lang: str, visit: VisitScope | None) -> tuple[str, str] | None:
    """Return (rendered answer, catalogue scope) for an inventory/wayfinding request."""
    if not zones:
        return None
    q = _normalize(message)
    copy = _COPY[lang]
    hall = zones.get("museum", {})
    themes = hall.get("topics", {}).get("topics", [])
    if _START.fullmatch(q):
        title = _zone_title("museum", hall, lang)
        return (copy["start"].format(hall=title), "site") if title else None
    matched = next((m for pattern in _PATTERNS if (m := pattern.fullmatch(q))), None)
    if matched is None:
        return None
    route = _identify(zones, matched.group("subject") or "", visit)
    if route is None:
        return None
    zone_id, topic_id = route
    joiner = "、" if lang == "zh" else "; "
    if zone_id == "site":
        lines = []
        for key in _ORDER:
            zone = zones.get(key)
            if not zone or not (title := _zone_title(key, zone, lang)):
                continue
            if key == "museum":
                summary = joiner.join(_names(themes, lang))
            elif zone.get("stories"):
                summary = joiner.join(_names(zone["stories"], lang, 3))
            else:
                summary = _one_paragraph(zone, lang)
            lines.append(f"**{title}**. {summary}".strip())
        if lines:
            return f"{copy['site'].format(count=len(lines))}\n\n{_bullets(lines)}", zone_id
    elif zone_id == "museum" and themes:
        if topic_id:
            topic = next((t for t in themes if t["id"] == topic_id), None)
            if topic is None or not (items := _names(topic.get("items", []), lang, 8)):
                return None
            return f"{copy['topic'].format(title=_title(topic, lang))}\n\n{_bullets(items)}", topic_id
        lines = []
        for theme in themes:
            title = _title(theme, lang)
            if title:
                items = _names(theme.get("items", []), lang, 2) if _ITEM_ASK.search(q) else []
                lines.append(f"**{title}**. {joiner.join(items)}".strip() if items else title)
        if lines:
            return f"{copy['hall'].format(count=len(lines))}\n\n{_bullets(lines)}", zone_id
    else:
        zone = zones.get(zone_id, {})
        title = _zone_title(zone_id, zone, lang)
        if items := _names(zone.get("stories", []), lang, 6):
            return f"{copy['zone'].format(title=title)}\n\n{_bullets(items)}", zone_id
        if summary := _one_paragraph(zone, lang):
            return summary, zone_id
    return None
