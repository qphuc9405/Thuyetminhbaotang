"""Hỏi lại khách khi câu hỏi thiếu chủ thể ("tốn bao nhiêu nhân lực") mà hội thoại và nơi đang xem không cho biết.

Quy tắc: biết chủ đề rồi thì KHÔNG hỏi lại. Mỗi lựa chọn là một câu hỏi đầy đủ mà kho có tư liệu trả lời
(`OPTIONS`, đoạn làm chứng ghi trong tests/test_clarify.py), khách bấm là hỏi luôn.
"""
from __future__ import annotations

import re

from .text_utils import fold

_ASPECTS = (
    ("manpower", re.compile(r"\b(?:nhan luc|nhan cong|suc nguoi|(?:bao nhieu|may) (?:nguoi|tho|cong nhan))\b"
                            r"|how many (?:people|workers|men)|多少人|多少工人")),
    ("cost", re.compile(r"\b(?:chi phi|kinh phi|ton kem|bao nhieu tien)\b|how much|\bcost\b|多少钱|费用")),
    ("loss", re.compile(r"\b(?:thiet hai|thuong vong|mat mat)\b|casualties|damage|伤亡|损失")),
    ("duration", re.compile(r"\b(?:keo dai|bao lau|may ngay|bao nhieu ngay|may nam|thoi gian)\b|how long|多久|多长时间")),
)
# Câu tiếng Anh, tiếng Trung không nêu chủ thể nào.
_BARE_EN_ZH = re.compile(
    r"(?:how many (?:people|workers|men)(?: (?:did (?:it|that) take|were (?:needed|involved)|worked on (?:it|that)))?"
    r"|how much did (?:it|that) cost|how long did (?:it|that) (?:take|last)|what (?:were|was) the (?:casualties|damage)"
    r"|what happened(?: then| next)?|(?:花了|用了|需要)?多少(?:人|工人|钱)|(?:花了|用了|持续了?)?(?:多久|多长时间)|(?:伤亡|损失)(?:如何|多少|怎么样)?)[\s?？.!]*", re.I)

# "Có gì?", "tôi hỏi gì?" là hỏi về bảo tàng hoặc cuộc trò chuyện, không phải câu thiếu chủ thể.
WHAT_IS_HERE = re.compile(r"\b(?:co gi|hoi gi|biet gi|lam gi)\b")

ASK = {
    "vi": "Bạn muốn hỏi về việc nào? Bạn chọn một gợi ý bên dưới, hoặc gõ tên sự việc, ví dụ “sơn cầu Hiền Lương”.",
    "en": "Which event do you mean? Pick a suggestion below, or type its name, for example “painting Hien Luong Bridge”.",
    "zh": "您想问哪件事？请点选下面的建议，或输入事件名称，例如“贤良桥刷漆”。",
}

# khía cạnh -> [(khu gần nhất, {ngôn ngữ: câu hỏi đầy đủ})]
OPTIONS: dict[str, tuple[tuple[str, dict[str, str]], ...]] = {
    "manpower": (
        ("bridge", {"vi": "Phía Nam điều bao nhiêu thợ sơn cầu Hiền Lương?",
                    "en": "How many workers did the southern side send to paint Hien Luong Bridge?",
                    "zh": "南方派了多少工人给贤良桥刷漆？"}),
        ("museum", {"vi": "Vĩnh Linh huy động bao nhiêu dân công khôi phục quốc lộ 1?",
                    "en": "How many labourers did Vinh Linh mobilise to restore National Route 1?",
                    "zh": "永灵动员了多少民工修复一号国道？"})),
    "cost": (
        ("museum", {"vi": "Tu bổ Bến đò B Tùng Luật tốn bao nhiêu tiền?",
                    "en": "How much did restoring Tung Luat ferry landing B cost?", "zh": "修缮松律B渡口花了多少钱？"}),
        ("monument", {"vi": "Công viên Thống Nhất có tổng mức đầu tư bao nhiêu?",
                      "en": "What is the total investment in Thong Nhat Park?", "zh": "统一公园的总投资是多少？"}),
        ("", {"vi": "Giá vé tham quan là bao nhiêu?", "en": "How much is a visit ticket?", "zh": "参观门票多少钱？"})),
    "loss": (
        ("museum", {"vi": "Vĩnh Linh có bao nhiêu người chết vì bom Mỹ từ 1965 đến 1968?",
                    "en": "How many people in Vinh Linh were killed by US bombing from 1965 to 1968?",
                    "zh": "1965年至1968年永灵有多少人死于美军轰炸？"}),
        ("museum", {"vi": "Bến đò Tùng Luật hứng chịu bao nhiêu bom đạn?",
                    "en": "How many bombs and shells hit Tung Luat ferry landing?", "zh": "松律渡口遭受了多少炸弹和炮弹？"})),
    "duration": (
        ("bridge", {"vi": "Phía Nam dự kiến sơn cầu Hiền Lương trong bao nhiêu ngày?",
                    "en": "How many days did the southern side plan for painting Hien Luong Bridge?",
                    "zh": "南方原计划用多少天给贤良桥刷漆？"}),
        ("museum", {"vi": "Đợt II sơ tán trẻ em Vĩnh Linh theo kế hoạch K.8 kéo dài bao lâu?",
                    "en": "How long did the second phase of the K8 evacuation of Vinh Linh children last?",
                    "zh": "永灵儿童K8疏散计划第二阶段持续了多久？"})),
    "general": (
        ("bridge", {"vi": "Cuộc “chọi màu sơn” trên cầu Hiền Lương diễn ra thế nào?",
                    "en": "How did the paint contest on Hien Luong Bridge unfold?", "zh": "贤良桥上的“斗漆”是怎样进行的？"}),
        ("flag", {"vi": "Cuộc chọi cờ ở Hiền Lương diễn ra thế nào?", "en": "How did the flag contest at Hien Luong unfold?",
                  "zh": "贤良的“斗旗”是怎样进行的？"}),
        ("museum", {"vi": "Cuộc “chọi loa” ở hai bờ diễn ra thế nào?", "en": "How did the loudspeaker contest unfold?",
                    "zh": "两岸的“斗喇叭”是怎样进行的？"})),
}

_GREETING = re.compile(r"^(?:xin )?(?:chao|cam on|hello|hi|hey|ok|vang|da|thanks?|thank you)\b|^(?:你好|谢谢)")
_QUESTION = re.compile(r"[?？]|\b(?:bao nhieu|bao lau|gi|nao|sao|ai|dau|the nao|khi nao|khong|thoi|how|what|when|where|who|why|which|no)\b|什么|怎|为什么|多少|哪|谁|吗|不")


def bare_foreign(message: str) -> bool:
    return bool(_BARE_EN_ZH.fullmatch(message.strip()))


def aspect_of(message: str) -> str:
    folded = fold(message)
    return next((name for name, pattern in _ASPECTS if pattern.search(folded)), "general")


def topical(question: str, lacks_subject) -> bool:
    """Câu trước có nêu chủ thể nào để câu này bám vào không."""
    return bool(question.strip()) and not (lacks_subject(question) or bare_foreign(question) or _GREETING.search(fold(question)))


def options(message: str, lang: str, zone_id: str | None = None) -> list[str]:
    rows = sorted(OPTIONS[aspect_of(message)], key=lambda row: row[0] != zone_id)  # việc ở khu đang xem lên trước
    return [texts[lang] for _, texts in rows]


def is_option(message: str) -> bool:
    return any(message.strip() in row.values() for rows in OPTIONS.values() for _, row in rows)


def archive_query(message: str) -> str:
    """Gợi ý tiếng Anh, tiếng Trung được tra kho bằng câu tiếng Việt cùng nghĩa (kho chủ yếu là tiếng Việt)."""
    text = message.strip()
    return next((row["vi"] for rows in OPTIONS.values() for _, row in rows if text in (row["en"], row["zh"])), message)


def merge_reply(message: str, history: list[dict]) -> str:
    """Khách gõ "sơn cầu" sau khi được hỏi lại -> "sơn cầu tốn bao nhiêu nhân lực". Khách hỏi câu khác thì giữ nguyên."""
    if len(history) < 2 or not history[-1].get("clarify") or history[-2].get("role") != "user":
        return message
    if _QUESTION.search(fold(message)) or _GREETING.search(fold(message)) or len(message.split()) > 8 or len(message) > 60:
        return message
    asked = history[-2]["content"].strip()
    words = set(re.findall(r"\w+", fold(message)))
    for _, texts in OPTIONS[aspect_of(asked)]:  # "sơn cầu" trúng một gợi ý: dùng nguyên câu đầy đủ đó
        for text in texts.values():
            if words and words <= set(re.findall(r"\w+", fold(text))):
                return text
    return f"{message.strip(' .,!')} {asked}"
