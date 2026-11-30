"""Hồ sơ trả lời theo loại câu hỏi: quyết định top_k, mở rộng đoạn lân cận, độ dài mục tiêu, giới hạn context và token.

Lý do: câu hỏi tra cứu một con số cần câu trả lời gọn; câu hỏi "kể lại câu chuyện 1954–1967" cần nhiều tư liệu
hơn (nhiều chương, nhiều trang) và đầu ra dài hơn. Độ dài là MỤC TIÊU THAM KHẢO, không phải yêu cầu viết thêm chữ:
nếu tư liệu không đủ, mô hình phải dừng và nói rõ giới hạn.
"""
from __future__ import annotations

import re
from dataclasses import replace
from dataclasses import dataclass

from .text_utils import fold


@dataclass(frozen=True)
class Profile:
    kind: str           # simple | event | entity | period | story
    top_k: int          # số đoạn lấy từ bộ truy xuất
    expand: int         # số kết quả đầu được bổ sung đoạn liền kề (cùng chương)
    words: tuple        # (min, max) số từ mục tiêu
    max_context: int    # ký tự context tối đa
    max_tokens: int     # num_predict cho LLM
    chronological: bool  # sắp context theo trang (kể chuyện theo thời gian)


PROFILES = {
    "simple": Profile("simple", 6, 0, (100, 180), 7000, 1100, False),
    "event": Profile("event", 8, 2, (200, 350), 12000, 1800, False),
    "entity": Profile("entity", 8, 2, (200, 350), 12000, 1800, False),
    "period": Profile("period", 10, 3, (350, 550), 13000, 2600, True),
    "story": Profile("story", 12, 4, (450, 700), 16000, 3400, True),
}

_STORY = re.compile(r"^(?:(?:hãy|xin|bạn có thể)\s+)?kể\b|thuyết minh cho|"
                    r"tell (?:me )?(?:the|a) story|narrate|whole story|walk me through|讲述|讲一讲|介绍一下.*历史", re.I)
_PERIOD = re.compile(r"(giai đoạn|thời kỳ|thời kì|so sánh|phân tích|từ năm \d{4} đến|\d{4}\s*[–-]\s*\d{4}|period|compare|analy[sz]e|between \d{4} and|时期|阶段|比较|分析)", re.I)
_SIMPLE = re.compile(r"(bao nhiêu|khi nào|ngày nào|năm nào|mấy giờ|ở đâu|là ai|how many|how much|how tall|how wide|when |what year|where |多少|几|何时|哪一年|哪里|多高|多宽)", re.I)
_EVENT = re.compile(r"(sự kiện|vụ |diễn ra|diễn biến|chuyện gì|xảy ra|what happened|event|incident|事件|发生)", re.I)
_DEEP = re.compile(r"(chi tiết|kỹ hơn|kĩ hơn|sâu|giải thích|vì sao|tại sao|ý nghĩa|in detail|explain|why|significance|详细|为什么|意义|解释)", re.I)
_AUDIENCE_KID = re.compile(r"(học sinh|trẻ em|chưa biết|đơn giản|for a student|for kids|simple terms|学生|孩子|简单)", re.I)
_AUDIENCE_TOUR = re.compile(r"(đoàn khách|khách tham quan|như đang thuyết minh|tour group|visitors|游客|讲解)", re.I)


def classify(message: str) -> Profile:
    m = message.strip()
    if _STORY.search(m):
        return PROFILES["story"]
    if _PERIOD.search(m):
        return PROFILES["period"]
    if _SIMPLE.search(m) and not _DEEP.search(m):
        return PROFILES["simple"]
    if _EVENT.search(m) or re.search(r"\d{1,2}[-/]\d{1,2}[-/]\d{4}", m):
        return PROFILES["event"]
    if _DEEP.search(m):
        return PROFILES["entity"]
    return PROFILES["entity"] if len(m.split()) > 6 else PROFILES["simple"]


def audience(message: str) -> str:
    if _AUDIENCE_KID.search(message):
        return "student"
    if _AUDIENCE_TOUR.search(message):
        return "tour"
    return "general"


def local_profile(profile: Profile, message: str) -> Profile:
    """CPU local: câu thông thường ngắn; vẫn giữ dư địa cho yêu cầu phân tích/kể chuyện."""
    story = profile.kind == "story"
    detailed = profile.kind == "period" or bool(_DEEP.search(message))
    return replace(profile, top_k=5 if story or detailed else 4, expand=0,
                   words=(120, 180) if story else (15, 95) if detailed else (5, 55),
                   max_context=5000 if story else 3400 if detailed else 2400,
                   max_tokens=850 if story else 280)


# Ý định dùng để xếp đoạn, độc lập với ngân sách dành cho câu trả lời.
INTENTS = tuple((kind, re.compile(pattern)) for kind, pattern in (
    ("cause", r"vi sao|tai sao|nguyen nhan|nham|muc dich|why|purpose|为什么|原因"),
    ("comparison", r"so sanh|khac nhau|giong nhau|cung o bo|deu.*bo|compare|difference|比较|区别"),
    ("time", r"nam nao|khi nao|ngay nao|thang nao|thoi diem|when|what year|何时|哪一年"),
    ("person", r"^ai\b|\bla ai\b|tuong ai|\bai (?:ky|may|va|giu|tham gia)\b|\bwho\b|谁"),
    ("architecture", r"kien truc|cau tao|ket cau|vat lieu|bang da|cao bao nhieu|chieu cao|nhieu nhip|phan khu|nha san|mai|architecture|how tall|材料|建筑"),
    ("meaning", r"y nghia|bieu trung|bieu tuong|goi len|the hien|symboliz|significance|意义|象征"),
    ("event", r"su kien|dien ra|xay ra|bien co|what happened|event|事件|发生"),
    ("introduction", r"gioi thieu|tong quan|la gi|dung de lam gi|co gi|introduce|overview|介绍"),
))


def intent(message: str, followup: bool = False) -> str:
    if followup:
        return "followup"
    query = fold(message)
    return next((kind for kind, pattern in INTENTS if pattern.search(query)), "lookup")
