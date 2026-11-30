"""Describe a known archive image from reviewed observations, never model guesses."""
import json
from pathlib import Path
import re

from .text_utils import fold


def describe_image(image, question, root: str):
    if image is None:
        return None
    path = Path(root) / "knowledge_base/image_visual_review.json"
    observations = json.loads(path.read_text())["observations"] if path.is_file() else {}
    observation = observations.get(image["image_id"]) or image["visual_description"]
    query = fold(question)
    if re.search(r"ngay chup|nam chup|chup.*nam|date|when|日期|哪年", query):
        date = image.get("estimated_date") or ""
        if not re.match(r"^\d{4}(?:-\d{2})?", date):
            return "Không thể xác định chính xác ngày chụp chỉ bằng cách nhìn ảnh này; metadata hiện ghi chưa xác định. [S1]"
        return f"Theo metadata đi kèm, ảnh được ghi thời điểm {date}; đây là thông tin từ hồ sơ, không phải suy đoán từ hình ảnh. [S1]"
    if re.search(r"^ai\b|\bla ai\b|ten nguoi.*la gi|danh tinh.*(?:la gi|nao)", query):
        caption = image.get("caption")
        if caption:
            return f"Theo chú thích nguồn: {caption} [S1] Tôi không xác nhận thêm danh tính người chỉ từ hình ảnh."
        return "Hồ sơ chưa có chú thích đủ để xác nhận danh tính người trong ảnh. Tôi chỉ có thể mô tả những gì nhìn thấy. [S1]"
    return f"Bạn có thể thấy: {observation} [S1]"
