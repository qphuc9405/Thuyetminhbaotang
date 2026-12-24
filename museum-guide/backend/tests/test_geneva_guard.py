"""Không để câu trả lời lẫn nơi ký Hiệp định Genève (Thụy Sĩ) với Hội nghị quân sự Trung Giã (Việt Nam)."""
import pytest

from app.services.geneva_guard import QUESTION, misplaces_signing
from app.services.text_utils import fold

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("answer", [
    "Hiệp định Genève được ký kết tại Trung Giã - Thái Nguyên vào năm 1954, nhằm đảm bảo việc thi hành các điều khoản.",
    "Hiệp định Giơ-ne-vơ năm 1954 được hai bên ký ở Trung Giã (Thái Nguyên).",
    "Trung Giã là nơi diễn ra lễ ký Hiệp định Genève.",
    "The Geneva Agreement was signed at Trung Gia in 1954.",
    "日内瓦协定于1954年在中嘉签署。",
])
def test_wrong_signing_place_is_caught(answer):
    assert misplaces_signing(answer)


@pytest.mark.parametrize("answer", [
    "Hiệp định Genève được ký tại Genève, Thụy Sĩ.",
    "Hiệp định Genève không được ký ở Trung Giã mà ở Genève, Thụy Sĩ.",
    "Hiệp định Genève được ký tại Genève, Thụy Sĩ, không phải ở Trung Giã.",
    "Sau khi Hiệp định Genève được ký kết, tại Trung Giã hai bên ký hiệp nghị thành lập Ủy ban Liên hiệp.",
    "Để thi hành Hiệp định Genève, hai bên ký hiệp nghị lập Ủy ban Liên hiệp tại Trung Giã.",
    "The Geneva Agreement was signed in Geneva, not at Trung Gia.",
    "日内瓦协定是在瑞士日内瓦签署的，不是在中嘉签署的。",
    "Xã Trung Giang nằm ở bờ Nam sông Bến Hải.",
])
def test_correct_answers_pass(answer):
    assert not misplaces_signing(answer)


def test_question_cue():
    assert QUESTION.search(fold("Hiệp định Giơ-ne-vơ ký ở đâu?")) and QUESTION.search(fold("Hội nghị Trung Giã là gì"))
    assert not QUESTION.search(fold("Bến đò ở xã Trung Giang"))
