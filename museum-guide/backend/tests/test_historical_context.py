from app.services.historical_context import dated_comparison_evidence, focus_dated_passage, material_evidence


def test_dated_lookup_keeps_materials_with_their_own_bridge_generation():
    chunk = {"content": "Năm 1950 xây cầu bê tông. Cầu dài 162m. Năm 1952 bắc lại cầu. Thân có 7 nhịp thép, mặt lát gỗ.", "source_type": "BOOK"}
    result = focus_dated_passage(chunk, ("1952",))
    assert result["content"] == "Năm 1952 bắc lại cầu. Thân có 7 nhịp thép, mặt lát gỗ."
    assert "1950" in chunk["content"]  # original evidence is unchanged


def test_comparisons_ranges_and_curator_disagreements_keep_full_context():
    chunk = {"content": "Năm 1950 và 1952 có các thế hệ cầu khác nhau.", "source_type": "BOOK"}
    assert focus_dated_passage(chunk, ("1952",)) is chunk
    assert focus_dated_passage(chunk, ("1950", "1952")) is chunk
    note = {"content": "Năm 1950 số liệu A. Năm 1952 số liệu B.", "source_type": "CURATOR_NOTE"}
    assert focus_dated_passage(note, ("1952",)) is note


def test_material_lookup_preserves_piers_spans_and_deck_as_distinct_components():
    source = {"S0": {"content": "Năm 1952 cầu có 7 nhịp, mặt rộng 4 m. Trụ bằng bê tông cốt thép, mặt lát gỗ, lan can cao 1 m.", "source_type": "WEB_ARTICLE", "source_title": "Bài viết"},
              "S1": {"content": "Năm 1952 bắc lại cầu. Cầu có 7 nhịp, trụ bê tông cốt thép, thân bằng thép, mặt lát gỗ.", "source_type": "BOOK", "source_title": "Sách lịch sử"}}
    evidence = material_evidence("Cầu năm 1952 có mấy nhịp, làm bằng vật liệu gì?", source, ("1952",))
    assert evidence == [("S1", "Theo Sách lịch sử: " + source["S1"]["content"])]
    assert material_evidence("Tên người thiết kế cầu?", source, ()) == []


def test_date_comparison_never_transfers_a_height_between_generations():
    source = {"S1": {"content": "Năm 1962 cột cờ cao 38,6 m.", "verification_status": "reviewed_verified"},
              "S2": {"content": "Năm 1954 cột cờ cao 12 m. Năm 1957 cột cờ cao 34,5 m.", "verification_status": "reviewed_verified"}}
    evidence = dated_comparison_evidence("Cột cờ cao 38,6 m là năm 1962 hay năm 1954?", source, ("1962", "1954"))
    assert evidence == [("S1", "Năm 1962 cột cờ cao 38,6 m."), ("S2", "Năm 1954 cột cờ cao 12 m.")]


def test_clause_annotations_preserve_purpose_actor_counteraction_and_intention():
    from app.services.historical_context import source_language_annotations
    text = "Đội B chuyển màu. Để hỗ trợ người dân, đội A sửa đường. Hễ nước dâng, đội A dùng thuyền. Thế nhưng đội B có ý kiến khác với ý đồ đổi tuyến đường."
    notes = source_language_annotations(text)
    purpose = next(n for n in notes if n["relation"] == "purpose_belongs_to_main_clause_actor_only")
    assert purpose["main_clause"].startswith("đội A") and purpose["purpose_clause"] == "hỗ trợ người dân"
    assert any(n["relation"] == "condition_and_counteraction_repeated" and n["response"].startswith("đội A") for n in notes)
    assert any(n["relation"] == "described_intention_not_an_accomplished_event" for n in notes)
    assert any(n["relation"] == "contrast_with_previous_sentence_not_its_cause" for n in notes)
