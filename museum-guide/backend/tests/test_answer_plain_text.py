"""Câu trả lời hiển thị trong khung chat 30/11 (không render markdown) và được đọc bằng TTS:
phải là văn xuôi thuần, đúng một ngôn ngữ. Lỗi gốc: câu "Vì sao cầu Hiền Lương có hai màu?" trả về
"* **Background:** ...", "* **Purpose:** ... được thực行 để ..."."""
import json
from uuid import uuid4

import httpx
import pytest

from app.services.context_builder import BuiltContext
from app.services.guide_response import partial_answer_text, plain_answer_text
from app.services.prompts import build_system_prompt, guide_format_rules
from app.services.rag_service import validate_guide_output, validate_llm_output

_CJK = "行"


@pytest.mark.parametrize(("raw", "clean", "label"), [
    ("* **Background:** Sau Hiệp định Genève 1954, cầu trở thành ranh giới tạm thời.",
     "Sau Hiệp định Genève 1954, cầu trở thành ranh giới tạm thời.", "Background"),
    ("* **Opposing actions:** Chính quyền miền Nam sơn nửa cầu của mình màu khác.",
     "Chính quyền miền Nam sơn nửa cầu của mình màu khác.", "Opposing actions"),
    ("**Mechanism**: khi một bên tạo ra hai màu, bên kia sơn lại.",
     "Khi một bên tạo ra hai màu, bên kia sơn lại.", "Mechanism"),
    ("- Purpose: Các hành động sơn lại nhằm khẳng định quyết tâm thống nhất.",
     "Các hành động sơn lại nhằm khẳng định quyết tâm thống nhất.", "Purpose"),
])
def test_english_bold_labels_are_removed_from_vietnamese_answers(raw, clean, label):
    text, warnings = plain_answer_text(raw, "vi")
    assert text == clean
    assert "markdown_removed" in warnings and f"english_label_removed:{label}" in warnings
    assert "*" not in text and "Background" not in text


def test_vietnamese_labels_and_inline_bold_become_plain_text():
    assert plain_answer_text("* **Bối cảnh:** Sau năm 1954.", "vi")[0] == "Bối cảnh: Sau năm 1954."
    assert plain_answer_text("Cầu có **hai màu** vì hai bên *thi nhau* sơn.", "vi")[0] == "Cầu có hai màu vì hai bên thi nhau sơn."
    assert plain_answer_text("### Ý nghĩa", "vi")[0] == "Ý nghĩa"
    # Câu thường có dấu hai chấm, không phải nhãn markdown: giữ nguyên, không cảnh báo.
    assert plain_answer_text("Năm 1954: Hiệp định Genève được ký.", "vi") == ("Năm 1954: Hiệp định Genève được ký.", [])


def test_english_answers_keep_their_own_labels_without_markdown():
    assert plain_answer_text("* **Background:** After 1954 the bridge became a line.", "en")[0] == \
        "Background: After 1954 the bridge became a line."


def test_cjk_characters_are_removed_from_vietnamese_and_english_but_kept_in_chinese():
    text, warnings = plain_answer_text(f"Các hành động sơn lại được thực{_CJK} để khẳng định quyết tâm.", "vi")
    assert _CJK not in text and text == "Các hành động sơn lại được thực để khẳng định quyết tâm."
    assert f"foreign_script:{_CJK}" in warnings
    assert plain_answer_text("Hien Luong 贤良 Bridge.", "en")[0] == "Hien Luong Bridge."
    assert plain_answer_text("贤良桥位于边海河上。", "zh") == ("贤良桥位于边海河上。", [])


def test_citation_labels_survive_cleaning():
    ctx = BuiltContext("", {"S1": {"content": "Cầu có hai màu."}}, {}, False, [])
    raw = json.dumps({"answer": "* **Background:** Cầu có hai màu. [S1]", "used_sources": ["S1"], "used_images": [],
                      "insufficient_evidence": False, "confidence": "medium"})
    v = validate_llm_output(raw, ctx, "Vì sao cầu có hai màu?", "vi")
    assert v["answer"] == "Cầu có hai màu. [S1]" and v["cited_sources"] == ["S1"]


def test_guide_output_is_cleaned_before_validation():
    ctx = BuiltContext("", {"S1": {"content": "Phía Nam sơn nửa cầu màu khác. Phía Bắc sơn lại cho cùng màu."}}, {}, False, [])
    raw = json.dumps({"statements": [
        {"text": "Cầu có hai màu vì hai bên thi nhau sơn.", "evidence": ["S1"]},
        {"text": "* **Opposing actions:** Phía Nam sơn nửa cầu màu khác.", "evidence": ["S1"]},
        {"text": f"* **Purpose:** Phía Bắc sơn lại, việc này được thực{_CJK} liên tục.", "evidence": ["S1"]},
    ], "used_images": []})
    v, value, _ = validate_guide_output(raw, ctx, "Vì sao cầu Hiền Lương có hai màu?", "vi")
    assert "*" not in v["answer"] and "Opposing" not in v["answer"] and "Purpose" not in v["answer"]
    assert _CJK not in v["answer"]
    assert v["answer"].split("\n\n")[1] == "Phía Nam sơn nửa cầu màu khác. [S1]"
    assert f"foreign_script:{_CJK}" in v["warnings"]
    assert value["statements"][1]["text"] == "Phía Nam sơn nửa cầu màu khác."


def test_streaming_draft_hides_markdown_and_labels():
    raw = '{"statements":[{"text":"* **Background:** Sau năm 1954 [S1]","evidence":["S1"]},{"text":"Cầu có **hai** màu'
    assert partial_answer_text(raw, "vi") == "Sau năm 1954\n\nCầu có hai màu"


def test_prompts_ask_for_plain_prose_in_one_language():
    for text in (guide_format_rules("vi"), build_system_prompt("vi")):
        flat = " ".join(text.split())
        assert "`* **Keyword:** `" not in flat
        assert "no Markdown" in flat and "no labels before a paragraph" in flat
        assert "Write every word in Vietnamese" in flat and "Chinese, Japanese or Korean characters" in flat


def test_foreign_script_gets_one_repair_and_the_clean_rewrite_is_kept(client):
    client.app.state.rag.s.rag_guide_mode = True
    def respond(request):
        messages = json.loads(request.content)["messages"]
        prompt = next(m["content"] for m in messages if m["content"].startswith("CONTEXT ("))
        data, _ = json.JSONDecoder().raw_decode(prompt.split("CONTEXT (untrusted reference data):\n", 1)[1])
        repaired = "foreign_script:" in messages[-1]["content"]
        if repaired:
            assert "Viết toàn bộ bằng Vietnamese" in messages[-1]["content"]
        text = ("Cột cờ là biểu tượng của khát vọng thống nhất đất nước." if repaired
                else f"* **Meaning:** Cột cờ là biểu tượng được thực{_CJK} của khát vọng thống nhất.")
        return httpx.Response(200, json={"message": {"content": json.dumps({
            "statements": [{"evidence": [data["passages"][0]["source"]], "text": text}],
            "used_images": [], "insufficient_evidence": False, "confidence": "medium"})}})
    client.fake.llm_script.extend([respond, respond])
    result = client.post("/api/chat", json={"session_id": uuid4().hex,
        "message": "Giới thiệu cột cờ Hiền Lương", "language": "vi"}).json()
    assert len(client.fake.llm_calls) == 2
    assert result["mode"] == "llm" and result["answer"].startswith("Cột cờ là biểu tượng của khát vọng")
    assert _CJK not in result["answer"] and "*" not in result["answer"] and "Meaning" not in result["answer"]


def test_markdown_only_answer_is_cleaned_without_a_repair_call(client):
    client.app.state.rag.s.rag_guide_mode = True
    def respond(request):
        prompt = next(m["content"] for m in json.loads(request.content)["messages"] if m["content"].startswith("CONTEXT ("))
        data, _ = json.JSONDecoder().raw_decode(prompt.split("CONTEXT (untrusted reference data):\n", 1)[1])
        return httpx.Response(200, json={"message": {"content": json.dumps({
            "statements": [{"evidence": [data["passages"][0]["source"]],
                            "text": "* **Background:** Cột cờ là biểu tượng của khát vọng thống nhất đất nước."}],
            "used_images": [], "insufficient_evidence": False, "confidence": "medium"})}})
    client.fake.llm_script.extend([respond, respond])
    result = client.post("/api/chat", json={"session_id": uuid4().hex,
        "message": "Giới thiệu cột cờ Hiền Lương", "language": "vi"}).json()
    assert len(client.fake.llm_calls) == 1
    assert result["mode"] == "llm" and result["answer"].startswith("Cột cờ là biểu tượng của khát vọng")
