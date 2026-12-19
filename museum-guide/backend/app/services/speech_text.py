"""Đổi kí hiệu đơn vị, toán học trong văn bản tiếng Việt thành chữ trước khi đưa vào giọng đọc.

Chỉ đổi văn bản gửi cho TTS, không đổi chữ hiển thị. Ví dụ:
    32 m → 32 mét; 108 m² → 108 mét vuông; 6-8km → 6 đến 8 ki-lô-mét; 500 W → 500 oát;
    19,5% → 19,5 phần trăm; 3,2×4,8 m → 3,2 nhân 4,8 mét; ~30 → khoảng 30; 45° → 45 độ.
Kí hiệu chỉ được đổi khi đứng ngay sau một con số, để chữ "m" hay "W" trong tên riêng, mã văn bản không bị đọc sai.
"""
from __future__ import annotations

import re

NUM = r"\d+(?:[.,]\d+)*"
# Thứ tự quan trọng: đơn vị dài (km², m²) phải đứng trước đơn vị ngắn (km, m).
UNITS_VI: list[tuple[str, str]] = [
    ("km²", "ki-lô-mét vuông"), ("km2", "ki-lô-mét vuông"),
    ("m²", "mét vuông"), ("m2", "mét vuông"),
    ("m³", "mét khối"), ("m3", "mét khối"),
    ("km/h", "ki-lô-mét một giờ"),
    ("km", "ki-lô-mét"), ("cm", "xăng-ti-mét"), ("mm", "mi-li-mét"), ("m", "mét"),
    ("kg", "ki-lô-gam"), ("ha", "héc-ta"),
    ("kW", "ki-lô-oát"), ("W", "oát"),
    ("°C", "độ C"), ("°", "độ"), ("%", "phần trăm"),
]
_UNIT_ALT = "|".join(re.escape(u) for u, _ in UNITS_VI)
_UNIT_WORD = dict(UNITS_VI)
# Sau đơn vị không được là chữ cái hoặc chữ số (để "5 mẹ", "3 ha-" … hay "M2" trong mã văn bản không bị đổi).
_END = r"(?:(?<=[%°²³])|(?![^\W_]))"  # kí hiệu (%, °, ², ³) thì không cần xét chữ đi sau

# 6-8km, 6 – 8 km → 6 đến 8 ki-lô-mét (chỉ khi có đơn vị theo sau, để không đụng ngày tháng 9-11-1958).
_RANGE = re.compile(rf"({NUM})\s*[-–—]\s*({NUM})\s*({_UNIT_ALT}){_END}")
# 3,2×4,8 m; 15cm x 10cm → nhân.
_TIMES = re.compile(rf"({NUM}(?:\s*(?:{_UNIT_ALT}))?)\s*[×x]\s*(?={NUM})")
_UNIT = re.compile(rf"({NUM})\s*({_UNIT_ALT}){_END}")
_ABOUT = re.compile(rf"[~≈]\s*(?={NUM})")


def spell_units_vi(text: str) -> str:
    text = _ABOUT.sub("khoảng ", text)
    text = _RANGE.sub(lambda m: f"{m[1]} đến {m[2]} {m[3]}", text)
    text = _TIMES.sub(lambda m: f"{m[1]} nhân ", text)
    def unit(m: re.Match) -> str:
        glued = m.end() < len(m.string) and m.string[m.end()].isalnum()  # "45°so" → "45 độ so"
        return f"{m[1]} {_UNIT_WORD[m[2]]}{' ' if glued else ''}"
    return _UNIT.sub(unit, text)


def speech_text(text: str, language: str) -> str:
    """Văn bản để đọc: tiếng Việt thì đổi kí hiệu thành chữ; ngôn ngữ khác giữ nguyên."""
    return spell_units_vi(text) if language == "vi" else text
