"""Kí hiệu đơn vị trong văn bản tiếng Việt được đọc thành chữ (mét, mét vuông...), chữ hiển thị không đổi."""
import pytest

from app.services.speech_text import speech_text, spell_units_vi


@pytest.mark.parametrize("src, spoken", [
    ("dài 120 m, rộng 2 m.", "dài 120 mét, rộng 2 mét."),
    ("lá cờ rộng 108 m².", "lá cờ rộng 108 mét vuông."),
    ("108 m2", "108 mét vuông"),
    ("cách xa 6-8km đều thấy", "cách xa 6 đến 8 ki-lô-mét đều thấy"),
    ("loa 500 W đường kính 1,72 m", "loa 500 oát đường kính 1,72 mét"),
    ("từ 19,5% (năm 1950)", "từ 19,5 phần trăm (năm 1950)"),
    ("tới 68kg với", "tới 68 ki-lô-gam với"),
    ("15cm x 10cm", "15 xăng-ti-mét nhân 10 xăng-ti-mét"),
    ("lá cờ khổ 3,2×4,8 m;", "lá cờ khổ 3,2 nhân 4,8 mét;"),
    ("bẻ góc 45°so với", "bẻ góc 45 độ so với"),
    ("chưa đến 1ha của", "chưa đến 1 héc-ta của"),
    ("~30 người", "khoảng 30 người"),
])
def test_units_are_spelled_out(src, spoken):
    assert spell_units_vi(src) == spoken


@pytest.mark.parametrize("src", ["Công văn 867-VP/M2", "có 5 mẹ con", "ngày 9-11-1958", "Sau 2 Mỹ", "B.52 ném bom"])
def test_letters_that_are_not_units_stay(src):
    assert spell_units_vi(src) == src


def test_only_vietnamese_is_changed():
    assert speech_text("a 32 m tower", "en") == "a 32 m tower"
    assert speech_text("cao 32 m", "vi") == "cao 32 mét"
