"""Bộ chấm so sánh model: chuẩn hoá số/ngày, nhận ra từ chối, thống kê, và đáp án mẫu phải tự đạt."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import compare_models as cm  # noqa: E402

QS = json.loads(cm.QUESTIONS.read_text(encoding="utf-8"))["questions"]


@pytest.mark.parametrize("text,key,expect", [
    ("ngày 9 tháng 11 năm 1958", "9/11/1958", True), ("On 2 August 1967", "2/8/1967", True), ("August 2, 1967", "8/1967", True),
    ("1967年8月2日", "2/8/1967", True), ("tháng 05-1955", "5/1955", True), ("cao 7,70m", "7.7", True), ("dài 178 m", "89", False),
    ("năm 2012", "12", False), ("cao 12,5 m", "12", False), ("8.120 giấy", "8120", True), ("138,6 m", "38.6", False),
])
def test_numbers_and_dates(text, key, expect):
    assert cm.has(key, cm.norm(text)) is expect


def test_every_reference_passes_its_own_facts_and_contexts_are_frozen():
    prompts = {r["id"]: r for r in map(json.loads, cm.PROMPTS.read_text(encoding="utf-8").splitlines())}
    assert len(QS) == 100 and sum(not q["answerable"] for q in QS) == 20
    for q in QS:
        assert prompts[q["id"]]["messages"]
        if q["answerable"]:
            assert cm.fact_ok(q, q["reference"]), q["id"]


def test_wrong_number_fails_even_when_wording_matches():
    q = next(q for q in QS if q["id"] == "RAG-002")
    assert not cm.fact_ok(q, "Sau Hiệp định Genève, cầu bị chia đôi, mỗi bên dài 178 m.")


def test_refusal_and_answer_format():
    assert cm.answer_text('{"statements": [], "used_images": []}') == ("", True)
    assert cm.answer_text("Cầu dài 178 m.") == ("Cầu dài 178 m.", False)
    assert cm.refused("Tư liệu hiện có không nêu tên nhà điêu khắc.", False)
    assert cm.refused("The archive does not mention the cost.", False) and cm.refused("资料中没有提到旗杆的重量。", False)
    assert not cm.refused("Tượng do nhà điêu khắc Nguyễn Văn A tạc.", False)
    assert not cm.refused("Có nguồn ghi 1966, nguồn khác ghi 1967. " * 5 + "Nguồn không nêu ngày.", True)


def test_statistics():
    assert cm.mcnemar([True] * 14 + [False] * 3, [False] * 14 + [True] * 3) == (14, 3, pytest.approx(0.01273, abs=1e-4))
    assert cm.holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    assert cm.parse_faith('{"claims":[{"text":"a","ok":true},{"text":"b","ok":false}]}')["score"] == 0.5
    assert cm.parse_grade('{"score": 9}') is None
