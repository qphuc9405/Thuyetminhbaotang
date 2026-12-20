"""Render model-authored guide paragraphs with application-owned source labels."""
import json
import re
from difflib import SequenceMatcher
from .text_utils import fold, split_sentences

# Loại câu cần ghi chủ thể + câu trích nguyên văn cho mỗi statement (Bước 7, kiểm chủ thể câu "vì sao").
ACTOR_KINDS = frozenset({"cause", "historical_explanation", "comparison"})
ACTOR_PROMPT = (
    "For this question every statement also has 'actor' and 'quote'. 'quote' is an exact excerpt of at most 25 words, "
    "copied from one of the statement's evidence passages in the passage's own language (never translated), that contains the main action "
    "or purpose the statement reports. 'actor' is who performs that action or holds that purpose, copied as the passage "
    "writes it (a name, or the narrator's own pronoun such as 'chúng ta'), and it must be the actor the quoted sentence "
    "itself gives that action or purpose to, never an actor from a neighbouring sentence. actor and quote are checked "
    "against the passages and are not shown to the visitor. This holds for the opening and closing statements too: pick the quote that carries the statement's main claim and the actor of that quote. Inside 'quote', write any double quotation mark of the passage "
    "as a single quote (') so the JSON stays valid. In first-person testimony, 'ta'/'chúng ta'/'we'/'我们' is the narrator's "
    "side and 'địch'/'họ'/'they'/'敌人' is the other side; when the same passage names the other side (for example "
    "'chính quyền miền Nam'), the narrator is NOT that side. In the statement text never give the narrator's actions to "
    "the side the passage names as the opponent; if no passage says which side the narrator belongs to, report it as the "
    "narrator's account (for example 'theo lời bà ..., phía bà ...') instead of naming a side."
)


# Chữ Hán/Kana/Hangul lọt vào câu trả lời tiếng Việt hoặc tiếng Anh (vd "thực行"): model đa ngữ đôi khi trộn chữ.
_FOREIGN_SCRIPT = re.compile(r"[\u2e80-\u2fdf\u3040-\u30ff\u3100-\u312f\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af\uf900-\ufaff]+")
# Đầu dòng kiểu markdown: "* ", "- ", "• ", "1. ", "### ".
_LINE_MARKER = re.compile(r"^[ \t]*(?:#{1,6}[ \t]+|[*+\-\u2022\u25cf][ \t]+|\d{1,2}[.)][ \t]+)")
# Nhãn in đậm ở đầu khối: "**Background:**", "**Bối cảnh**:", "__Purpose:__".
_BOLD_LABEL = re.compile(r"^(\*\*|__)[ \t]*([^*_\n:]{1,40}?)[ \t]*(?::[ \t]*\1|\1[ \t]*:)[ \t]*")
# Nhãn trơn ngay sau dấu đầu dòng: "* Background: ...".
_PLAIN_LABEL = re.compile(r"^([A-Za-z][A-Za-z'/&\- ]{0,38}?)[ \t]*:[ \t]+")
_ASCII_LABEL = re.compile(r"[A-Za-z][A-Za-z'/&\- ]{0,39}")
_EMPHASIS = re.compile(r"(\*\*|__)(.+?)\1|(?<![\w*])\*(?!\s)([^*\n]+?)(?<!\s)\*(?![\w*])")


def plain_answer_text(text: str, lang: str | None = None) -> tuple[str, list[str]]:
    """Đưa một khối trả lời về văn xuôi thuần, đúng ngôn ngữ. Trả (văn bản, cảnh báo).

    Khung chat và TTS hiển thị/đọc nguyên văn, nên không để lại markdown: bỏ dấu đầu dòng, tiêu đề, ** và *.
    Với câu trả lời không phải tiếng Anh, nhãn tiếng Anh ở đầu khối ("**Background:**") bị bỏ hẳn; nhãn đúng
    ngôn ngữ được giữ ở dạng chữ thường ("Bối cảnh: ..."). Với vi/en, chữ Hán/Kana/Hangul bị bỏ và báo
    `foreign_script:` để vòng sửa yêu cầu model viết lại. Không đổi nội dung nào khác.
    """
    warnings: list[str] = []
    labels: list[str] = []
    out = []
    for line in (text or "").split("\n"):
        had_marker = bool(_LINE_MARKER.match(line))
        line = _LINE_MARKER.sub("", line)
        m = _BOLD_LABEL.match(line)
        if m:
            label, rest = m.group(2).strip(), line[m.end():]
            if lang != "en" and _ASCII_LABEL.fullmatch(label):
                labels.append(label)
                line = rest[:1].upper() + rest[1:]
            else:
                line = f"{label}: {rest}"
        elif had_marker and lang != "en":
            m = _PLAIN_LABEL.match(line)
            if m and len(m.group(1).split()) <= 4:
                labels.append(m.group(1).strip())
                line = line[m.end():m.end() + 1].upper() + line[m.end() + 1:]
        if had_marker or m:
            warnings.append("markdown_removed")
        cleaned = _EMPHASIS.sub(lambda e: e.group(2) or e.group(3), line)
        if cleaned != line:
            warnings.append("markdown_removed")
        out.append(cleaned)
    text = "\n".join(out)
    if lang in ("vi", "en"):
        found = _FOREIGN_SCRIPT.findall(text)
        if found:
            warnings.append("foreign_script:" + "".join(dict.fromkeys(found)))
            text = _FOREIGN_SCRIPT.sub("", text)
            text = re.sub(r"[ \t]{2,}", " ", text)
            text = re.sub(r"[ \t]+([,.;:!?])", r"\1", text)
    if labels:
        warnings.append("english_label_removed:" + ",".join(dict.fromkeys(labels)))
    return text.strip(), list(dict.fromkeys(warnings))


def clean_guide_statements(value, lang: str | None = None) -> list[str]:
    """Làm sạch `text` của mọi statement tại chỗ (xem plain_answer_text). Trả các cảnh báo gộp."""
    warnings: list[str] = []
    if not isinstance(value, dict) or not isinstance(value.get("statements"), list):
        return warnings
    for statement in value["statements"]:
        if isinstance(statement, dict) and isinstance(statement.get("text"), str):
            statement["text"], found = plain_answer_text(statement["text"], lang)
            warnings.extend(w for w in found if w not in warnings)
    return warnings


def evidence_catalog(source_map):
    return {f"{label}.{i}": {"source": label, "quote": sentence}
            for label, chunk in source_map.items()
            for i, sentence in enumerate(split_sentences(chunk["content"]), 1)}


def guide_schema(source_map, image_labels, max_statements=4, actor_fields=False):
    images = list(image_labels)
    item = {"type": "object", "additionalProperties": False, "required": ["evidence", "text"],
            "properties": {
                "text": {"type": "string", "minLength": 1},
                "evidence": {"type": "array", "minItems": 1, "maxItems": 5,
                             "items": {"type": "string", "enum": list(source_map)}}}}
    if actor_fields:
        item["required"] = ["evidence", "actor", "quote", "text"]
        item["properties"] = {"evidence": item["properties"]["evidence"],
                              "actor": {"type": "string", "minLength": 1},
                              "quote": {"type": "string", "minLength": 1},
                              "text": item["properties"]["text"]}
    return {"type": "object", "additionalProperties": False,
        "required": ["statements", "used_images"],
        "properties": {
            "statements": {"type": "array", "maxItems": max_statements, "items": item},
            "used_images": ({"type": "array", "items": {"type": "string", "enum": images}}
                            if images else {"type": "array", "maxItems": 0})}}


def _norm(text):
    return " ".join(re.findall(r"\w+", fold(text or "")))


# Đại từ ngôi thứ nhất của người kể (lời nhân chứng): "chúng ta cũng sơn…".
_FIRST_PERSON = re.compile(r"\b(?:chung ta|chung toi|phia ta|ta|we|our|us)\b|我们|咱们|我方")
# Dấu hiệu mệnh đề mục đích, so trên chữ có dấu (không fold: "để" khác "đề", "dễ").
_PURPOSE = re.compile(r"(?<!\w)(?:để|nhằm|in order to|so as to|aimed? to|to (?:show|affirm|assert|express|demonstrate|"
                      r"signal|symboli[sz]e|declare))(?!\w)|为了|以表|以示|表明|旨在|目的", re.I)
# Câu dẫn lời ("…", bà X kể lại): tên ở đây là người kể, không phải bên đối lập.
_SPEECH = re.compile(r"\b(?:ke lai|ke|chia se|cho biet|nho lai|tam su|noi|said|says|recalled|recalls|told)\b|说|回忆")
_ACTOR_STOP = {"cua", "va", "cac", "nhung", "the", "of", "and", "phia", "ben", "side"}
# Nhóm đồng nghĩa cùng một phía (không bao giờ trộn Bắc với Nam) để giảm từ chối nhầm trên model dự phòng.
_ACTOR_ALIAS_GROUPS = (
    ("bo bac", "phia bac", "mien bac", "bac viet nam", "viet nam dan chu cong hoa", "north bank", "the north", "north vietnam", "北岸", "北方"),
    ("bo nam", "phia nam", "mien nam", "nam viet nam", "chinh quyen sai gon", "chinh quyen mien nam", "nguy quyen sai gon", "south bank", "the south", "south vietnam", "南岸", "南方"),
)


def _has_phrase(phrase, sentence_norm):
    return bool(re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", sentence_norm))


def _actor_in(actor, sentence_norm):
    """Chủ thể có trong câu: nguyên cụm, cùng nhóm đồng nghĩa một phía, hoặc >= 60% từ có nghĩa của cụm."""
    if not actor:
        return False
    if _has_phrase(actor, sentence_norm):
        return True
    for group in _ACTOR_ALIAS_GROUPS:
        if any(_has_phrase(alias, actor) for alias in group) and any(_has_phrase(alias, sentence_norm) for alias in group):
            return True
    words = [w for w in actor.split() if len(w) > 1 and w not in _ACTOR_STOP]
    have = set(sentence_norm.split())
    return bool(words) and sum(w in have for w in words) >= max(2, -(-len(words) * 6 // 10))


_CLAUSE_END = re.compile(r"[,.;:!?\"“”()，。；：]")


def _purpose_words(text):
    """Từ có nghĩa của các mệnh đề mục đích ('để …', 'nhằm …') trong một câu, tính tới hết mệnh đề."""
    out = set()
    for m in _PURPOSE.finditer(text):
        clause = _CLAUSE_END.split(text[m.end():], maxsplit=1)[0]
        out.update(w for w in _norm(clause).split() if len(w) > 1 and w not in _ACTOR_STOP)
    return out


def _moved_purpose(text, content, idx, quote):
    """Mục đích trong lời văn trùng (>= 3 từ và >= 60%) với mệnh đề mục đích của một câu nguồn KHÁC câu trích,
    trong khi câu trích không có mệnh đề mục đích đó: lỗi bê mục đích của chủ thể này sang chủ thể kia."""
    said = _purpose_words(text)
    if len(said) < 3:
        return None
    own = _purpose_words(quote)
    for i, sentence in enumerate(split_sentences(content)):
        if i == idx:
            continue
        theirs = _purpose_words(sentence)
        common = said & theirs
        if len(common) >= 3 and len(common) >= 0.6 * min(len(said), len(theirs)) and len(common & own) < len(common) / 2:
            return " ".join(sorted(common))
    return None


def _near_sentence(parts, sentences):
    words = " ".join(parts).split()
    candidates = [(i, s) for i, s in enumerate(sentences)] + [
        (i, f"{sentences[i]} {sentences[i + 1]}") for i in range(len(sentences) - 1)
    ]
    for i, sentence in candidates:
        have = sentence.split()
        matched = sum(b.size for b in SequenceMatcher(None, words, have, autojunk=False).get_matching_blocks())
        if matched >= 0.88 * len(words):
            return i
    return None


def check_actor_quote(statement, source_map):
    """Kiểm 'actor' và 'quote' của một statement. Trả [(mã cảnh báo, chi tiết cho vòng sửa)].

    - quote phải là chuỗi con (sau fold, bỏ dấu câu) của một đoạn trong evidence của chính statement;
    - actor phải có trong câu chứa quote; hoặc ở câu liền trước khi câu chứa quote không có đại từ ngôi
      thứ nhất. Câu có 'chúng ta' của người kể mà actor là bên được gọi tên ở chỗ khác trong đoạn thì sai
      (lỗi gán mục đích của người kể cho bên kia).
    """
    actor, quote = statement.get("actor"), statement.get("quote")
    if not isinstance(actor, str) or not actor.strip() or not isinstance(quote, str) or not quote.strip():
        return [("actor_quote_missing", "Thiếu actor hoặc quote.")]
    labels = list(dict.fromkeys(str(key).split(".")[0] for key in statement.get("evidence") or []))
    # Quote có thể gồm vài mảnh nguyên văn nối bằng "…"; mỗi mảnh phải có trong cùng một đoạn, đúng thứ tự.
    parts = [_norm(x) for x in re.split(r"…|\.{3}|\[\.\.\.\]", quote)]
    parts = [x for x in parts if x]
    a = _norm(actor)
    # Ưu tiên đoạn statement trích; sau đó mọi đoạn khác trong ngữ cảnh (vẫn là nguyên văn nguồn).
    for label in labels + [x for x in source_map if x not in labels]:
        chunk = source_map.get(label)
        if chunk is None or not parts:
            continue
        text, pos = _norm(chunk["content"]), 0
        sentences = [_norm(x) for x in split_sentences(chunk["content"])]
        for part in parts:
            pos = text.find(part, pos)
            if pos < 0:
                break
            pos += len(part)
        q = parts[0]
        if pos < 0:
            # Model hay thêm/bớt một hai chữ khi chép ("nước Pháp" thay cho "Pháp"): chấp nhận khi >= 90% số từ
            # của quote khớp theo đúng thứ tự trong một câu nguồn. Quote ngắn (< 6 từ) vẫn phải khớp nguyên văn.
            near = _near_sentence(parts, sentences) if len(" ".join(parts).split()) >= 6 else None
            if near is None:
                continue
            q = sentences[near]
        head = " ".join(q.split()[:4])
        idx = next((i for i, x in enumerate(sentences) if q in x), None)
        if idx is None:
            idx = next((i for i, x in enumerate(sentences) if head in x), 0)
        sentence = sentences[idx]
        prev = sentences[idx - 1] if idx > 0 else ""
        moved = _moved_purpose(statement.get("text") or "", chunk["content"], idx, quote)
        if moved:
            return [(f"purpose_not_in_quote:{label}",
                     f"{label}: đoạn văn nêu mục đích '{moved}', nhưng trong nguồn mục đích này thuộc một câu khác với "
                     "câu trích (có thể của chủ thể khác). Chép câu nguồn nêu mục đích ấy làm quote và lấy chủ thể của "
                     "chính câu đó; nếu nguồn không nêu mục đích này cho chủ thể của đoạn thì bỏ mục đích.")]
        if _actor_in(a, sentence):
            return []
        quote_norm = " ".join(parts)
        if not _FIRST_PERSON.search(quote_norm) and _actor_in(a, quote_norm):
            return []
        first_person = _FIRST_PERSON.search(sentence)
        elsewhere = any(_actor_in(a, x) and not _SPEECH.search(x) for i, x in enumerate(sentences) if i != idx)
        if first_person and elsewhere:
            return [(f"actor_not_in_quote:{label}",
                     f"{label}: câu chứa quote có chủ thể ngôi thứ nhất của người kể ('{first_person.group(0)}'), "
                     f"còn actor '{actor}' là bên được nhắc ở câu khác. Hành động/mục đích trong quote thuộc về người kể "
                     f"và phía của họ, không thuộc '{actor}'.")]
        if not first_person and _actor_in(a, prev):
            return []
        if not first_person and idx > 0:
            # Câu không có đại từ ngôi thứ nhất (vd câu nêu mục đích/bối cảnh tiếp nối chủ đề đoạn):
            # chấp nhận nếu chủ thể đã xuất hiện ở các câu trước trong cùng đoạn và câu trích không nêu phe đối lập.
            prior_text = " ".join(sentences[:idx])
            opposing = any(
                any(_has_phrase(alias, a) for alias in _ACTOR_ALIAS_GROUPS[g])
                and any(_has_phrase(alias, sentence) for alias in _ACTOR_ALIAS_GROUPS[1 - g])
                for g in (0, 1)
            )
            if not opposing and _actor_in(a, prior_text):
                return []
        if first_person:
            return []  # actor là tên phía người kể, đoạn không nhắc tên này ở chỗ khác: không tự kiểm được.
        return [(f"actor_not_in_quote:{label}",
                 f"{label}: actor '{actor}' không có trong câu chứa quote hay câu liền trước. "
                 "Chọn quote nêu đúng hành động/mục đích của actor, hoặc sửa actor theo câu nguồn.")]
    return [(f"quote_not_in_evidence:{'/'.join(labels)}",
             f"quote không phải nguyên văn của đoạn {', '.join(labels)}: chép đúng một cụm trong đoạn đó.")]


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


# Dòng cuối mới có dấu đầu dòng/tiêu đề, chưa có chữ: "*", "- ", "##", "1.".
_OPEN_MARKER_LINE = re.compile(r"^[ \t]*(?:#{1,6}|[*+\-\u2022\u25cf]|\d{1,2}[.)]?)?[ \t]*$")
# Nhãn tiếng Anh có thể đang viết dở sau dấu đầu dòng ("* Backgr"), chưa tới dấu ":".
_OPEN_PLAIN_LABEL = re.compile(r"[A-Za-z][A-Za-z'/&\- ]{0,38}")
_EMPHASIS_TOKEN = re.compile(r"\*\*|__|\*|_$")


def _hold_open_markdown(text: str, lang: str | None) -> str:
    """Cắt phần đuôi markdown chưa khép của một khối đang stream, để plain_answer_text không phải xoá lại
    chữ đã gửi (gây sự kiện `reset`, chữ nhảy trên khung chat). Phần bị giữ hiện ra khi model viết tiếp."""
    head, sep, line = text.rpartition("\n")
    if _OPEN_MARKER_LINE.match(line):
        return head
    marker = _LINE_MARKER.match(line)
    body_start = marker.end() if marker else 0
    body = line[body_start:]
    if marker and lang != "en" and _OPEN_PLAIN_LABEL.fullmatch(body) and len(body.split()) <= 4:
        return head + sep + line[:body_start]
    open_at: dict[str, int] = {}
    for tok in _EMPHASIS_TOKEN.finditer(body):
        mark = tok.group()
        if mark == "_":
            open_at.setdefault(mark, tok.start())
        elif mark in open_at:
            del open_at[mark]
        else:
            open_at[mark] = tok.start()
    if open_at:
        body = body[:min(open_at.values())]
    return head + sep + line[:body_start] + body


def partial_answer_text(raw: str, lang: str | None = None) -> str:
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
                    texts.append(value if closed else _hold_open_markdown(value, lang))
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
        # plain_answer_text tự strip; strip trước sẽ biến "* " thành "*" và dấu đầu dòng lọt ra bản nháp.
        text = plain_answer_text(_OPEN_LABEL.sub("", _FULL_LABEL.sub("", text)), lang)[0]
        if text:
            parts.append(text)
    return "\n\n".join(parts)
