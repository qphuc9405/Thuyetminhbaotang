"""Lời dẫn biên tập cho câu gợi ý và quy tắc trình bày chung cho Qwen."""
from __future__ import annotations

import re

from .text_utils import fold

NARRATION_RULES = (
    "\nSpeak as a guide to a visitor, not as someone summarizing search results. Start with the direct answer, "
    "then point out one concrete detail from the evidence and, if supported, why it mattered. "
    "Use 2–5 short sentences and write one connected narration in answer. "
    "Do not repeat an answer as an explanation: when answer is supported, return an empty explanation. "
    "Only use explanation when the archive cannot answer but you can provide useful general context. "
    "A refusal, an assertion that no record exists, and a list of irrelevant results are not an explanation; "
    "leave both fields empty if you cannot give substantive information. "
    "For Geneva, keep the temporary military line distinct from a political or territorial border. "
    "For loudspeakers, do not turn competing broadcasts into friendly cooperation without evidence."
)

# Each narration is checked against named records in the active archive before use.
# Full matches avoid replacing questions about one date, one particular landing or a different agreement.
_STOPS = (
    (
        re.compile(r"hiep dinh geneve(?: nam 1954)? (?:quy dinh|noi) gi (?:ve|doi voi) (?:vi tuyen 17|gioi tuyen(?: quan su tam thoi)?)"),
        ("V17-gioi-tuyen-vi", "V17-tuyen-bo-vi", "V17-mat-song-vi"),
        "Theo Hiệp định đình chỉ chiến sự năm 1954, đường giới tuyến dùng để phân chia khu vực tập kết "
        "của lực lượng hai bên. Mỗi phía có một vùng phi quân sự làm vùng đệm, rộng tối đa 5 km. "
        "Tuyên bố cuối cùng tại Genève nói rõ đây là giới tuyến quân sự tạm thời, không phải biên giới "
        "chính trị hay lãnh thổ. [S1][S2]\n\n"
        "Khi xem bản đồ, quý khách hãy tìm sông Bến Hải. Giới tuyến men theo một đoạn sông, rồi tiếp tục về phía tây. "
        "Vì vậy, tên gọi quen thuộc “vĩ tuyến 17” không có nghĩa đường giới tuyến luôn chạy đúng theo một vĩ độ. [S3]",
    ),
    (
        re.compile(r"(?:he thong )?(?:loa(?: phat thanh| phong thanh)?|truyen thanh) (?:o |cua )?(?:hai bo|doi bo)"
                   r"(?: song ben hai)? (?:dung de lam gi|co vai tro gi|dung nhu the nao)"),
        ("V17-truyen-thanh-vi",),
        "Những chiếc loa đưa tiếng nói của mỗi bên vượt qua sông Bến Hải, đến cả người nghe ở bờ đối diện. "
        "Theo Nhân Dân, đôi bờ từng tăng công suất loa để tiếng phát thanh của mình vang xa hơn. "
        "Ở bờ Bắc, ngoài các bản tin còn có ca nhạc, kịch nói và dân ca. "
        "Chi tiết đó giúp quý khách hiểu vì sao câu chuyện này được gọi là “đấu loa”. [S1]",
    ),
    (
        re.compile(r"(?:cac )?ben do (?:tren |o |doc )?song(?: hien luong)? ben hai "
                   r"(?:co vai tro gi|dung de lam gi|co y nghia gi)"),
        ("V17-ben-do-b-vi", "V17-ben-do-a-vi", "V17-ben-do-c-vi"),
        "Các bến đò giúp nối hai bờ Bến Hải. Trong chiến tranh, những chuyến đò còn đưa người và hàng hóa qua sông. "
        "Hồ sơ di tích kể câu chuyện ấy qua các bến Cửa Tùng, Tùng Luật và Lũy.\n\n"
        "Nếu xem ảnh đài tưởng niệm Tùng Luật, quý khách sẽ thấy hình tượng những con thuyền đang lao tới. "
        "Đó là cách công trình gợi lại những chuyến vượt sông thời chiến. [S1]",
    ),
)

# Catch common prose refusals even if a model fills the fallback field instead of returning "".
_NO_EXPLANATION = re.compile(
    r"^(?:xin loi[,.]?\s*)?(?:toi\s+)?(?:"
    r"(?:khong co|chua co|khong tim thay|chua tim thay|khong the tim thay|toi chua tim thay)\s+(?:du\s+)?"
    r"(?:thong tin|tu lieu|du lieu|can cu|bang chung)"
    r"|(?:cac )?(?:doan trich(?: dan)?|tai lieu|tu lieu|ho so)(?:\s+\w+){0,5}\s+(?:khong|chua)\s+(?:noi|de cap|co|cung cap|ghi)"
    r"|(?:i (?:could not|couldn't|cannot|can't|did not) find|there (?:is|are) no)\s+(?:enough\s+)?(?:information|records?|evidence)"
    r"|(?:没有|未找到|无法找到)(?:足够的?|相关的?)?(?:资料|信息|记录))"
)


def editorial_narration(index, message: str, lang: str) -> tuple[str, list[dict]] | None:
    """Return a verified editorial reply and one evidence record per cited source."""
    if lang != "vi":
        return None
    normalized = " ".join(re.sub(r"[^\w\s]", " ", fold(message)).split())
    for pattern, ids, text in _STOPS:
        if not pattern.fullmatch(normalized):
            continue
        if any(cid not in index.by_id for cid in ids):
            return None
        records = [index.chunk(cid) for cid in ids]
        if any(record.get("verification_status") != "reviewed_verified" or not record.get("source_url") for record in records):
            return None
        sources = {}
        for record in records:
            sources.setdefault(record["source_id"], record)
        return text, list(sources.values())
    return None


def substantive_explanation(text: str) -> str:
    return "\n\n".join(
        paragraph.strip() for paragraph in re.split(r"\n\s*\n", text.strip())
        if paragraph.strip() and not _NO_EXPLANATION.match(fold(paragraph.strip().lstrip("*# ")))
    )
