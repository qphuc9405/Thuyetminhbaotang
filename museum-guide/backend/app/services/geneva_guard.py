"""Chặn lẫn Hiệp định Genève (ký ở Genève, Thụy Sĩ) với Hội nghị quân sự Trung Giã (họp ở Việt Nam, 7/1954).

Sách Đôi bờ giới tuyến tr. 60 viết "Để đảm bảo cho việc thi hành Hiệp định, tại Trung Giã ... ký hiệp nghị thành lập
Ủy ban Liên hiệp". Model nhỏ đọc đoạn này rồi trả lời "Hiệp định Genève được ký tại Trung Giã". Code chỉ phát hiện và
trả lại cho model viết lại, không viết hộ câu trả lời.
"""
from __future__ import annotations

import re

from .text_utils import fold

_GENEVA = r"(?:geneve|geneva|gio[\s-]*ne[\s-]*vo)"
_TRUNG_GIA = r"trung gia\b"
# "Hiệp định Genève được ký (kết) tại Trung Giã" và dạng đảo "Trung Giã là nơi ký Hiệp định Genève".
_WRONG = tuple(re.compile(p) for p in (
    rf"hiep dinh[^.;\n]{{0,40}}{_GENEVA}[^.;\n]{{0,60}}?\bky\b[^.;,\n]{{0,30}}?\b(?:tai|o)\b[^.;\n]{{0,25}}?{_TRUNG_GIA}",
    rf"{_TRUNG_GIA}[^.;\n]{{0,50}}?\b(?:noi|dia diem)\b[^.;\n]{{0,25}}?\bky\b[^.;,\n]{{0,15}}?hiep dinh[^.;,\n]{{0,30}}?{_GENEVA}",
    rf"{_GENEVA}[^.;\n]{{0,60}}?\bsigned\b[^.;,\n]{{0,25}}?\b(?:at|in)\b[^.;,\n]{{0,20}}?{_TRUNG_GIA}"))
# Đoạn khớp có các từ này là câu nói đúng (phủ định, nêu Thụy Sĩ, hoặc văn bản KHÁC ký ở Trung Giã).
_FINE = re.compile(r"\bkhong\b|\bnot\b|thuy si|switzerland|hiep nghi|bien ban|uy ban|commission|khac")
QUESTION = re.compile(rf"{_GENEVA}|{_TRUNG_GIA}|日内瓦|中嘉")
REQUIREMENT = (
    "Hiệp định Genève 1954 and the Trung Giã military conference are two different events. The Agreement was signed in "
    "Geneva, Switzerland. Trung Giã is a place in Vietnam where the two armies met in July 1954 on military matters and "
    "signed other texts (such as the one creating the Joint Commission). Never say the Geneva Agreement was signed at Trung Giã.")


def misplaces_signing(answer: str) -> bool:
    """Có câu nào nói Hiệp định Genève được ký ở Trung Giã không."""
    if re.search(r"日内瓦协[定议][^。；不]{0,20}(?:在|于)[^。；]{0,8}中嘉[^。；]{0,8}签", answer or ""):
        return True
    text = fold(answer or "")
    return any(not _FINE.search(m[0]) for pattern in _WRONG for m in pattern.finditer(text))
