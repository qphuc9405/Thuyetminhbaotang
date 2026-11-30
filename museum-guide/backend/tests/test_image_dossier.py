import json

from app.services.image_dossier import describe_image


def test_observation_does_not_guess_names_or_invent_activity(tmp_path):
    folder = tmp_path / "knowledge_base"
    folder.mkdir()
    (folder / "image_visual_review.json").write_text(json.dumps({"observations": {"IMG050": "Người phụ nữ đang khâu vá lá cờ."}}))
    image = {"image_id": "IMG050", "visual_description": "Người phụ nữ", "caption": None, "estimated_date": "Chưa xác định"}
    answer = describe_image(image, "Ảnh IMG050 nói về hoạt động gì?", str(tmp_path))
    assert "khâu vá" in answer and "[S1]" in answer
    assert "tập thể dục" not in answer
    assert "chưa xác định" in describe_image(image, "Ngày chụp ảnh này?", str(tmp_path))
    assert "chưa có chú thích" in describe_image(image, "Người này là ai?", str(tmp_path))
