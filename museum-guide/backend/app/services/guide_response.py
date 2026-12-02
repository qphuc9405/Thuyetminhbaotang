"""Render model-authored guide paragraphs with application-owned source labels."""
import json
import re
from .text_utils import split_sentences


def evidence_catalog(source_map):
    return {f"{label}.{i}": {"source": label, "quote": sentence}
            for label, chunk in source_map.items()
            for i, sentence in enumerate(split_sentences(chunk["content"]), 1)}


def guide_schema(source_map, image_labels, max_statements=4):
    images = list(image_labels)
    return {"type": "object", "additionalProperties": False,
        "required": ["statements", "used_images"],
        "properties": {
            "statements": {"type": "array", "maxItems": max_statements, "items": {
                "type": "object", "additionalProperties": False, "required": ["evidence", "text"],
                "properties": {
                    "text": {"type": "string", "minLength": 1},
                    "evidence": {"type": "array", "minItems": 1, "maxItems": 5,
                                 "items": {"type": "string", "enum": list(source_map)}}}}},
            "used_images": ({"type": "array", "items": {"type": "string", "enum": images}}
                            if images else {"type": "array", "maxItems": 0})}}


def render_guide_response(value, source_map):
    """Only existing source IDs can become citations; preserve model-authored prose.

    Recorded sentence IDs remain readable for regression replays. Existing labels
    do not establish entailment; semantic review is still needed.
    """
    if not isinstance(value, dict) or not isinstance(value.get("statements"), list):
        return None
    catalog = {**evidence_catalog(source_map), **{label: {"source": label, "quote": chunk["content"]}
                                               for label, chunk in source_map.items()}}
    sentences, used = [], []
    for statement in value["statements"]:
        if not isinstance(statement, dict):
            return None
        text, evidence = statement.get("text"), statement.get("evidence")
        if not isinstance(text, str) or not text.strip() or not isinstance(evidence, list) or not evidence:
            return None
        if any(not isinstance(key, str) or key not in catalog for key in evidence):
            return None
        citation_pattern = r"\[(S\d+(?:\s*[,;、]\s*S\d+)*)\]"
        inline_labels = [label for group in re.findall(citation_pattern, text)
                         for label in re.findall(r"S\d+", group)]
        if any(label not in source_map for label in inline_labels):
            return None
        text = re.sub(r"[ \t]*" + citation_pattern, "", text)
        labels = list(dict.fromkeys(catalog[key]["source"] for key in evidence))
        sentences.append(text.strip() + " " + "".join(f"[{label}]" for label in dict.fromkeys(labels)))
        used.extend(labels)
    insufficient = value.get("insufficient_evidence", not sentences) is True
    if not sentences and not insufficient:
        return None
    return json.dumps({"answer": "\n\n".join(sentences) or "Insufficient evidence.",
        "used_sources": list(dict.fromkeys(used)), "used_images": value.get("used_images", []),
        "insufficient_evidence": insufficient,
        "confidence": value.get("confidence", "low" if insufficient else "medium")}, ensure_ascii=False)


_PROSE_KEYS = ("text", "answer")
_ESCAPES = {'"': '"', "\\": "\\", "/": "/", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
_FULL_LABEL = re.compile(r"[ \t]*\[S\d+(?:\s*[,;、]\s*S\d+)*\]")
_OPEN_LABEL = re.compile(r"[ \t]*\[(?:S\d*(?:\s*[,;、]\s*(?:S\d*)?)*)?$")


def _scan_string(raw, i):
    """Giải mã chuỗi JSON bắt đầu sau dấu `"` tại vị trí i; chịu được chuỗi bị cắt giữa chừng.

    Trả (giá_trị, vị_trí_tiếp, đã_đóng). Escape còn dở ở cuối thì dừng trước nó.
    """
    out, n = [], len(raw)
    while i < n:
        c = raw[i]
        if c == '"':
            return "".join(out), i + 1, True
        if c != "\\":
            out.append(c)
            i += 1
            continue
        if i + 1 >= n:
            break
        e = raw[i + 1]
        if e in _ESCAPES:
            out.append(_ESCAPES[e])
            i += 2
            continue
        if e != "u":
            i += 2  # escape không hợp lệ: bỏ qua
            continue
        hex4 = raw[i + 2:i + 6]
        if len(hex4) < 4:
            break
        try:
            cp = int(hex4, 16)
        except ValueError:
            i += 2
            continue
        i += 6
        if 0xD800 <= cp < 0xDC00:  # nửa đầu của cặp surrogate: cần nửa sau
            low = raw[i:i + 6]
            if len(low) < 6:
                i -= 6
                break
            try:
                lo = int(low[2:], 16) if low.startswith("\\u") else -1
            except ValueError:
                lo = -1
            if 0xDC00 <= lo < 0xE000:
                out.append(chr(0x10000 + ((cp - 0xD800) << 10) + (lo - 0xDC00)))
                i += 6
            continue
        if 0xDC00 <= cp < 0xE000:
            continue  # nửa sau đứng lẻ
        out.append(chr(cp))
    return "".join(out), n, False


def partial_answer_text(raw: str) -> str:
    """Phần văn xuôi đọc được từ JSON model đang sinh (có thể bị cắt giữa chừng).

    Chỉ lấy giá trị của khoá `text` (statements, guide mode) hoặc `answer` (chế độ cũ); không lấy mã
    nguồn hay nhãn ảnh. Các statement nối bằng một dòng trống. Nhãn [S1], [S1, S2] và nhãn đang viết
    dở ở cuối bị bỏ. Đây chỉ là BẢN NHÁP để hiển thị, chưa qua kiểm nguồn.
    """
    start = raw.find("{")
    if start < 0:
        return ""
    texts, stack, i, n = [], [], start, len(raw)
    while i < n:
        c = raw[i]
        if c == '"':
            value, i, closed = _scan_string(raw, i + 1)
            top = stack[-1] if stack else None
            if top is not None and top["kind"] == "{":
                if top["expect_key"]:
                    top["key"], top["expect_key"] = (value if closed else None), False
                elif top["key"] in _PROSE_KEYS:
                    texts.append(value)
            if not closed:
                break
            continue
        if c in "{[":
            stack.append({"kind": c, "expect_key": c == "{", "key": None})
        elif c in "}]":
            if stack:
                stack.pop()
        elif c == "," and stack and stack[-1]["kind"] == "{":
            stack[-1]["expect_key"], stack[-1]["key"] = True, None
        i += 1
    parts = []
    for text in texts:
        text = _OPEN_LABEL.sub("", _FULL_LABEL.sub("", text)).strip()
        if text:
            parts.append(text)
    return "\n\n".join(parts)
