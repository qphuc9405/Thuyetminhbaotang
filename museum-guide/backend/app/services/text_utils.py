"""Tiện ích văn bản: chuẩn hoá, bỏ dấu (để tìm kiếm chịu lỗi OCR dấu), tách từ, nhận diện ngôn ngữ."""
from __future__ import annotations

import re
import unicodedata

_VI_SPECIFIC = set("ăâêôơưđĂÂÊÔƠƯĐ")
_VI_TONE = re.compile("[̣̀́̃̉]")
_CJK = re.compile(r"[一-鿿]")
_EN_STOP = {"the", "of", "and", "why", "what", "when", "where", "who", "how", "was", "were", "is", "are", "did", "does",
            "in", "at", "to", "for", "on", "about", "between", "which", "tell", "me", "a", "an", "bridge", "river", "line"}
_VI_UNACCENTED = {"la", "cua", "khong", "nhu", "gi", "tai", "sao", "nao", "nhung", "duoc", "cac", "mot", "va", "trong",
                  "co", "den", "vi", "ve", "voi", "khi", "nam", "ai", "o", "dau", "bao", "gio", "the"}


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s or "")


def fold(s: str) -> str:
    """Hạ chữ thường, bỏ dấu, đ→d. Dùng cho chỉ mục tìm kiếm (OCR hay sai dấu: Hiền/Hiển)."""
    s = (s or "").lower().replace("đ", "d").replace("Đ", "d")
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s


_TOKEN = re.compile(r"[a-z0-9]+")


def tokenize(folded: str) -> list[str]:
    return _TOKEN.findall(folded)


def detect_language(text: str) -> str:
    """vi | en | zh. Heuristic nhẹ, không phụ thuộc thư viện ngoài."""
    t = nfc(text or "")
    if not t.strip():
        return "vi"
    cjk = len(_CJK.findall(t))
    letters = sum(ch.isalpha() for ch in t) or 1
    if cjk / letters > 0.2:
        return "zh"
    if any(ch in _VI_SPECIFIC for ch in t) or _VI_TONE.search(unicodedata.normalize("NFD", t)):
        return "vi"
    toks = tokenize(t.lower())
    en = sum(1 for w in toks if w in _EN_STOP)
    vi = sum(1 for w in toks if w in _VI_UNACCENTED and w not in _EN_STOP)
    return "en" if en >= vi and en > 0 else ("vi" if vi else "en")


_WORD = re.compile(r"\w+", re.UNICODE)


def clear_language(text: str) -> str | None:
    """Ngôn ngữ hiển nhiên của câu hỏi (zh khi có chữ Hán, vi khi phần lớn từ có dấu tiếng Việt), ngược lại None.

    Dùng để trả lời theo ngôn ngữ người dùng gõ thay vì ngôn ngữ giao diện. Câu tiếng Anh chỉ chứa tên riêng có dấu
    ("Why is Hiền Lương bridge two-coloured?"), cụm quá ngắn ("Hiền Lương") hay tiếng Việt không dấu đều không đủ rõ nên trả None.
    """
    t = nfc(text or "")
    letters = sum(ch.isalpha() for ch in t)
    if not letters:
        return None
    if len(_CJK.findall(t)) / letters > 0.2:
        return "zh"
    words = [w for w in _WORD.findall(t) if not w.isdigit()]
    if not words:
        return None
    marked = sum(1 for w in words if any(ch in _VI_SPECIFIC for ch in w) or _VI_TONE.search(unicodedata.normalize("NFD", w)))
    ratio = marked / len(words)
    en = sum(1 for w in words if fold(w) in _EN_STOP and fold(w) != "the" and fold(w) == w.lower())
    if len(words) >= 3 and (ratio >= 0.7 or (ratio >= 0.5 and en == 0)):
        return "vi"
    vi_plain = sum(1 for w in words if w.lower() in _VI_UNACCENTED and w.lower() not in _EN_STOP)
    if marked == 0 and en >= 2 and vi_plain == 0:
        return "en"
    return None


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[\.\!\?;”\"])\s+(?=[A-ZÀ-ỴĐ“\"(\[0-9])", text.replace("\n", " "))
    return [p.strip() for p in parts if p.strip()]


# Lỗi OCR chắc chắn trong sách "Đôi bờ giới tuyến" (đo 22/12: 120/604 đoạn ghi "Hiển Lương"). Chỉ sửa chữ, không đụng
# con số; dùng cho đoạn đưa vào pha viết và phần nguồn hiển thị, KHÔNG sửa kho tư liệu gốc.
_OCR_FIXES = [
    (re.compile(r"\bHiển Lương\b"), "Hiền Lương"),
    (re.compile(r"\bcẩu Hiền Lương\b"), "cầu Hiền Lương"),
    (re.compile(r"\bCẩu Hiền Lương\b"), "Cầu Hiền Lương"),
    (re.compile(r"\bTour DA1Z\b"), "Tour DMZ"),
]


def fix_ocr(text: str) -> str:
    text = nfc(text)
    for pattern, good in _OCR_FIXES:
        text = pattern.sub(good, text)
    return text
