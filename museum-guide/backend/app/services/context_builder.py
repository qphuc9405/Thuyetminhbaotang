"""Dựng context cho LLM: đoạn văn kèm nguồn/trang/trạng thái xác minh + metadata ảnh. Tài liệu truy xuất là DỮ LIỆU,
không phải chỉ thị: nội dung bị gói trong thẻ và các dòng giống chỉ thị bị vô hiệu hoá."""
from __future__ import annotations

from dataclasses import dataclass

from ..core.security import looks_like_injection, neutralize_context
from .text_utils import fold, split_sentences, tokenize


@dataclass
class BuiltContext:
    text: str
    source_map: dict  # "S1" -> chunk dict
    image_map: dict   # "I1" -> image dict
    truncated: bool
    injection_flags: list


def _page_label(c: dict) -> str:
    if c.get("printed_page") is None:
        if c.get("provision"):
            return c["provision"]
        if c.get("pdf_page") is not None:
            a, b = c["pdf_page"], c.get("pdf_page_end") or c["pdf_page"]
            return f"PDF {a}" if a == b else f"PDF {a}–{b}"
        return c.get("section") or "n/a"
    a, b = c["printed_page"], c.get("printed_page_end") or c["printed_page"]
    return f"tr.{a}" if a == b else f"tr.{a}–{b}"


def focused_excerpt(body: str, focus: set[str], limit: int) -> str:
    """Giữ các câu chứa nhiều từ khoá câu hỏi nhất (theo thứ tự gốc) thay vì cắt phần đầu đoạn."""
    sentences = split_sentences(body)
    if len(body) <= limit or len(sentences) < 2:
        return body
    scored = sorted(range(len(sentences)), key=lambda i: (-len(focus & set(tokenize(fold(sentences[i])))), i))
    keep, used = set(), 0
    for i in scored:
        if keep and used + len(sentences[i]) + 1 > limit:
            continue
        keep.add(i)
        used += len(sentences[i]) + 1
    return " ".join(sentences[i] for i in sorted(keep))


def build_context(chunks: list[dict], images: list[dict], *, max_chars: int = 7000, compact: bool = False,
                  focus: set[str] | None = None, excerpt_chars: int = 520) -> BuiltContext:
    parts, smap, imap, flags = [], {}, {}, []
    used, truncated = 0, False
    notes = [c for c in chunks if c["source_type"] == "CURATOR_NOTE"][:1]
    reserved = min(max_chars // 3, 750) if notes else 0
    for c in [*(c for c in chunks if c["source_type"] != "CURATOR_NOTE"), *notes]:
        sid = f"S{len(smap) + 1}"
        if looks_like_injection(c["content"]):
            flags.append(c["chunk_id"])
        body = neutralize_context(c["content"])
        if compact and focus and len(body) > excerpt_chars:
            body = focused_excerpt(body, focus, excerpt_chars)
            c = {**c, "content": body}
            truncated = True
        elif compact and len(body) > 900:
            end = body.rfind(". ", 450, 900)
            body = body[:end + 1 if end >= 0 else 900]
            c = {**c, "content": body}
            truncated = True
        location = _page_label(c)
        if c.get("config_id") == "kb-import-v1" and c.get("section") and (c.get("printed_page") or c.get("pdf_page")):
            location += f" | mục=\"{c['section']}\""
        head = (f"[{sid}] nguồn={c['source_id']} | loại={c['source_type']} | tài liệu=\"{c['source_title']}\" | vị trí={location}"
                f" | chương=\"{c.get('chapter') or '-'}\" | xác minh={c.get('verification_status')}")
        if compact:
            head = f"[{sid}] {c['source_type']} | {c['source_title']} | {location} | {c.get('verification_status')}"
        shell = f"<doc id=\"{sid}\">\n{head}\n"
        limit = max_chars - (reserved if c["source_type"] != "CURATOR_NOTE" else 0)
        space = limit - used - len(shell) - len("\n</doc>\n")
        if space <= 0 or (space < 120 and smap):
            truncated = True
            continue
        if len(body) > space:
            body = body[:space].rstrip()
            truncated = True
        block = f"{shell}{body}\n</doc>"
        parts.append(block)
        used += len(block) + 1
        smap[sid] = {**c, "content": body}
    for j, im in enumerate(images, 1):
        iid = f"I{j}"
        cap = ""
        if im.get("caption"):
            st = im.get("caption_status") or ""
            where = f"chú thích trong bài {st.split(':')[1]}" if st.startswith("document_caption") else "chú thích sách"
            cap = f" | {where}=\"{im['caption']}\""
        if (im.get("metadata_basis") or {}).get("title") == "filename":
            cap += " | tiêu đề/thời gian/địa điểm theo mô tả đi kèm ảnh (CHƯA xác minh – khi nhắc phải nói rõ là chưa xác minh, không nhận dạng người)"
        block = (f"<img id=\"{iid}\">\n[{iid}] ảnh={im['image_id']} | tiêu đề=\"{im['title']}\" | thời gian={im['time_period']} | địa điểm=\"{im['location']}\" (độ chắc chắn: {im['location_confidence']})"
                 f"{cap}\nMô tả nhìn thấy: {im['visual_description'][:420]}\n</img>")
        if compact:
            block = f'<img id="{iid}">[{iid}] {im["title"]} | {im["time_period"]}. Không suy đoán người hoặc niên đại ảnh.</img>'
        if used + len(block) > max_chars + 1500:
            truncated = True
            break
        parts.append(block); used += len(block); imap[iid] = im
    if not smap:
        parts.append("(KHÔNG có đoạn tư liệu liên quan nào được truy xuất.)")
    return BuiltContext("\n".join(parts), smap, imap, truncated, flags)
