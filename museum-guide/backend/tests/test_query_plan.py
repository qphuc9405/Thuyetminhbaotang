import pytest

from app.services.query_plan import followup_years, guide_answer_plan, guide_instructions, is_hall_introduction, missing_evidence_fields, prepare_question
from app.services.answer_profiles import intent


def test_normalization_preserves_negation_dates_and_measurements():
    p = prepare_question("  Cầu\u200b Hiền Lương không phải xây năm 1952, dài 182,97 m à?  ")
    assert p.canonical == "Cầu Hiền Lương không phải xây năm 1952, dài 182,97 m à?"
    assert p.years == ("1952",)
    assert "không phải" in p.canonical


def test_alias_does_not_invent_a_historical_answer():
    p = prepare_question("hiep dinh gio-ne-vo ky ngay nao?")
    assert "Genève" in p.canonical
    assert not p.years


@pytest.mark.parametrize("question,field,unrelated,direct", [
    ("Ai là kỹ sư thiết kế cầu năm 1952?", "designer_identity", "Cầu xây năm 1952.", "Kỹ sư thiết kế là A."),
    ("Số hiệu bản vẽ cầu là gì?", "drawing_identifier", "Cầu dài 178 m.", "Số hiệu bản vẽ là HL-12."),
    ("Mã kiểm kê chiếc loa này?", "inventory_identifier", "Loa có công suất 500 W.", "Mã kiểm kê HL-42."),
])
def test_missing_slot_cannot_be_replaced_by_a_related_fact(question, field, unrelated, direct):
    p = prepare_question(question)
    assert field in p.requested_fields
    assert field in missing_evidence_fields(p, [unrelated])
    assert field not in missing_evidence_fields(p, [direct])


def test_first_visit_and_image_intents_are_explicit():
    p = prepare_question("Lần đầu tới đây, ảnh này nói về điều gì?")
    assert p.welcome and p.image_question
    assert "[S#]" in guide_instructions(p, "vi")


@pytest.mark.parametrize("question", ["Chiến tranh ảnh hưởng đời sống thế nào?", "Sự hình thành giới tuyến ra sao?"])
def test_historical_phrases_are_not_misread_as_image_requests(question):
    assert not prepare_question(question).image_question


def test_followup_keeps_explicit_user_date_without_inventing_or_overriding_it():
    previous = "Cột cờ năm 1962 cao bao nhiêu?"
    assert followup_years(prepare_question("Còn lá cờ trên cột đó?"), previous, True) == ("1962",)
    assert followup_years(prepare_question("Còn năm 1957?"), previous, True) == ("1957",)
    assert followup_years(prepare_question("Sau đó thay đổi thế nào?"), previous, True) == ()
    assert followup_years(prepare_question("Lá cờ này rộng bao nhiêu?"), previous, False) == ()


def test_device_purpose_is_not_replaced_by_exhibition_introduction():
    assert is_hall_introduction(prepare_question("Tôi lần đầu tới bảo tàng, giới thiệu ngắn giúp tôi?"))
    assert not is_hall_introduction(prepare_question("Loa 500 W được sử dụng để làm gì?"))
    assert not is_hall_introduction(prepare_question("Lần đầu tôi thấy loa 500 W, dùng để làm gì?"))


def test_why_different_is_a_causal_question_not_just_a_comparison():
    assert intent("Vì sao cầu Hiền Lương sơn hai màu khác nhau?") == "cause"
    assert intent("Hai màu sơn khác nhau như thế nào?") == "comparison"


def test_answer_plan_requires_causes_and_actions_without_inventing_historical_facts():
    p = guide_answer_plan(prepare_question("Vì sao cầu có hai màu?"), "cause")
    assert p["kind"] == "cause" and any("EACH side" in part for part in p["requirements"])
    assert not p["years_explicitly_requested"]
    assert "1954" not in str(p)


def test_verification_question_requests_a_direct_verdict_not_a_generic_description():
    p = guide_answer_plan(prepare_question("Bến đò B có phải là cầu Hiền Lương không?"), "lookup")
    assert p["kind"] == "verification"


def test_image_plan_requires_caption_attribution_and_visible_evidence():
    plan = guide_answer_plan(prepare_question("Ảnh IMG043 cho thấy hoạt động gì?"), "lookup")
    assert plan["kind"] == "image"
    assert any("Attribute EVERY" in rule for rule in plan["requirements"])
    assert any("intention" in rule for rule in plan["requirements"])


def test_function_question_does_not_become_a_place_introduction():
    plan = guide_answer_plan(prepare_question("Loa 500 W được sử dụng để làm gì?"), "introduction")
    assert plan["kind"] == "function"
    assert any("FIRST" in rule for rule in plan["requirements"])
    assert any("bank location" in rule for rule in plan["requirements"])


def test_bridge_material_question_has_a_complete_requested_component_checklist():
    plan = guide_answer_plan(prepare_question("Cây cầu năm 1952 có mấy nhịp, làm bằng vật liệu gì?"), "architecture")
    assert any("number of bridge spans" in rule for rule in plan["requirements"])
    assert any("AND the deck" in rule for rule in plan["requirements"])
    assert "concrete" not in str(plan) and "wood" not in str(plan)


def test_sculptural_symbol_is_not_misclassified_as_a_photo_question():
    p = prepare_question("Hình tượng người mẹ và em bé trong tượng đài mang ý nghĩa gì?")
    assert not p.image_question
    assert guide_answer_plan(p, "meaning")["kind"] == "meaning"
    assert prepare_question("Hình tượng người mẹ trong ảnh IMG015 có ý nghĩa gì?").image_question
