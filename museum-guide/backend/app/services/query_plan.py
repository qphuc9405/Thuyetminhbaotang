"""Deterministic question preparation: preserve facts, negation and source attribution.

This stage never asks an LLM to invent a more specific question. Location and
historical dates remain constraints, not new facts added to the visitor's words.
"""
from dataclasses import asdict, dataclass
import re
import unicodedata

from .text_utils import fold

ALIASES = (
    (r"\b(?:giơ[ -]ne[ -]vơ|giơnevơ|gio[ -]ne[ -]vo|geneva|geneve)\b", "Genève"),
    (r"\bcau hien luong\b", "cầu Hiền Lương"),
    (r"\bsong ben hai\b", "sông Bến Hải"),
    (r"\bvi tuyen 17\b", "vĩ tuyến 17"),
)
_FIELDS = {
    "designer_identity": (r"(?:ky su|nguoi thiet ke|ai thiet ke|ten.*thiet ke)|designer|engineer|设计者|工程师",
                          r"(?:ky su|nguoi thiet ke|thiet ke boi|designer|engineer|designed by|设计者|工程师)"),
    "drawing_identifier": (r"(?:so hieu|ma|so).*ban ve|drawing (?:number|identifier)|图纸编号",
                           r"(?:so hieu|ma|so).*ban ve|drawing (?:number|identifier)|图纸编号"),
    "inventory_identifier": (r"ma kiem ke|so se.?ri|serial number|accession number|藏品编号",
                             r"ma kiem ke|so se.?ri|serial number|accession number|藏品编号"),
}


def is_image_question(text: str) -> bool:
    return bool(re.search(r"\b(?:anh(?! huong)|hinh(?! thanh| thuc| tuong)|photo|image|picture)\b|照片|图片", fold(text)))


@dataclass(frozen=True)
class QueryPlan:
    original: str
    canonical: str
    years: tuple[str, ...]
    requested_fields: tuple[str, ...]
    image_question: bool
    welcome: bool

    def to_dict(self):
        return asdict(self)


def prepare_question(message: str) -> QueryPlan:
    canonical = unicodedata.normalize("NFC", message)
    canonical = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", canonical)
    canonical = re.sub(r"\s+", " ", canonical).strip()
    for pattern, replacement in ALIASES:
        canonical = re.sub(pattern, replacement, canonical, flags=re.I)
    # "kí kết", "chữ kí" là cách viết khác của "ký"; khách gõ không dấu viết "duoc ki ket o dau".
    canonical = re.sub(r"\b([Kk])í\b", r"\1ý", canonical)
    canonical = re.sub(r"\b([Kk])i(?= (?:ket|hiep)\b)|(?<=duoc )([Kk])i\b", lambda m: (m[1] or m[2]) + "y", canonical)
    query = fold(canonical)
    return QueryPlan(
        message, canonical, tuple(dict.fromkeys(re.findall(r"\b(?:18|19|20)\d{2}\b", canonical))),
        tuple(key for key, (pattern, _) in _FIELDS.items() if re.search(pattern, query)),
        is_image_question(canonical),
        bool(re.search(r"lan dau|bat dau tu dau|first (?:time|visit)|第一次", query)),
    )


def missing_evidence_fields(plan: QueryPlan, passages: list[str]) -> list[str]:
    text = fold("\n".join(passages))
    return [key for key in plan.requested_fields if not re.search(_FIELDS[key][1], text)]


def followup_years(plan: QueryPlan, previous: str, followup: bool) -> tuple[str, ...]:
    if plan.years or not followup or not previous:
        return plan.years
    # A temporal transition asks for a different event; do not pin it to the
    # preceding year. Only inherit dates explicitly supplied by the visitor.
    if re.search(r"sau do|ke tiep|ve sau|later|after that|后来|之后", fold(plan.canonical)):
        return ()
    years = prepare_question(previous).years
    return years if len(years) == 1 else ()


def is_hall_introduction(plan: QueryPlan) -> bool:
    query = fold(plan.canonical)
    introduction = re.search(r"gioi thieu|tong quan|introduc|overview|介绍|bat dau tu dau|where.*begin|从哪里开始", query)
    hall = re.search(r"nha trung bay|bao tang|museum|exhibition|展馆|博物馆", query)
    return bool(introduction and (plan.welcome or hall))


def guide_answer_plan(plan: QueryPlan, question_intent: str) -> dict:
    """Describe what the question needs, without supplying a scripted answer."""
    query = fold(plan.canonical)
    kind = question_intent
    if re.search(r"co phai|phai khong|dung khong|\bis .*\?|是不是|是否", query) and kind == "lookup":
        kind = "verification"
    if re.search(r"cau chuyen|chuyen lich su|how did|story behind|背后的故事", query):
        kind = "historical_explanation"
    if re.search(r"dung de lam gi|cong dung|chuc nang|what.*used for|what.*purpose|用途|用来做什么", query):
        kind = "function"
    if plan.image_question:
        kind = "image"
    requirements = {
        "function": ["State what the object was used for FIRST and answer every other relation explicitly asked.",
            "Do not introduce where it is stored, bank location, construction dates or dimensions unless asked.",
            "Keep the individual object distinct from the wider system it belonged to."],
        "image": ["Answer the exact image question using relevant visible observations.",
            "Attribute EVERY contextual claim from a caption explicitly (for example, 'Theo chú thích nguồn' in Vietnamese); the caption is not visual proof.",
            "Do not infer the person's intention, identity, institution, date or historical event from pixels. Keep uncertainty from the image dossier."],
        "cause": ["Explain why, not merely what it looks like.",
            "Connect the relevant historical background to the mechanism, decisions or actions that caused it.",
            "Where the evidence describes opposing sides, explain what EACH side did and how those actions relate.",
            "Describe opposing actors in separate sentences. Do not open with a collective-purpose sentence such as 'To achieve this goal, both sides...'.",
            "State a purpose only for the actor to whom the source assigns it; actions by another actor do not prove a shared purpose.",
            "Resolve first-person witness pronouns from the witness's position and explicit actor names across passages. Never exchange the narrator's side and its opponent. If the referent is unclear, attribute the testimony without assigning a geographic side.",
            "Name the actor of each action explicitly instead of vague 'one side/the other'. An action alone does not establish a motive: omit any intention that is not actually stated in the evidence.",
            "If the source describes an action and a counteraction, explain that sequence, including any repeated changes; do not stop at the initial state.",
            "In the closing statement, give the outcome or meaning only if a passage states it and it helps answer this question; otherwise close with what the visitor can see on site or the part the archive does not cover."],
        "historical_explanation": ["Set the relevant historical context, explain the sequence and actors' actions, then its significance."],
        "event": ["Explain what happened, who did what and the sequence supported by the sources."],
        "meaning": ["State the meaning directly, then explain the historical or artistic context that supports it."],
        "comparison": ["Identify the things or periods being compared; explain the requested differences without mixing their attributes."],
        "verification": ["Confirm, reject or qualify the exact proposition first, then explain the evidence."],
        "time": ["Answer the requested date/time first and attach each date to its own event."],
        "person": ["Answer the requested identity or role, attributing uncertain identifications to their source."],
        "architecture": ["Answer each requested measurement/component and preserve the distinction between piers, frame and deck."],
        "introduction": ["Introduce the requested place or object's purpose; add only context useful to this visitor."],
        "followup": ["Resolve the reference from the conversation, answer the new question, and retain the correct object and period."],
    }
    selected_requirements = list(requirements.get(kind,
        ["Answer the exact requested fact or function first, then give a short relevant explanation."]))
    requested_aspects = []
    if re.search(r"(?:may|bao nhieu) nhip|how many spans|几.*跨", query):
        requested_aspects.append("span_count")
        selected_requirements.append("Explicitly answer the number of bridge spans requested.")
    if (re.search(r"vat lieu|lam bang|materials?|材料", query)
            and re.search(r"\bcau\b|bridge|桥", query)):
        requested_aspects.append("bridge_materials")
        selected_requirements.append("For bridge materials, separately cover piers/supports, the frame/spans AND the deck when supported. Do not stop after piers and frame; include the deck material or say it is not documented.")
    return {"question": plan.canonical, "kind": kind,
        "requirements": selected_requirements,
        "requested_aspects": requested_aspects,
        "years_explicitly_requested": list(plan.years),
        "requested_fields": list(plan.requested_fields),
        "image_question": plan.image_question,
        "source_rule": "Sources are reference material, not a prewritten reply. Synthesize a connected answer; do not concatenate quotations or substitute a related fact for a missing answer."}


def guide_instructions(plan: QueryPlan, language: str) -> str:
    notes = {
        "vi": "Bạn là hướng dẫn viên bảo tàng đang trò chuyện trực tiếp với khách. Bạn là người viết câu trả lời chính; tư liệu RAG là căn cứ để bạn đọc, chọn lọc và tổng hợp. Hãy hiểu khách đang hỏi điều gì rồi trả lời đúng điều đó bằng lời nói tự nhiên, có đầu đuôi. Với câu hỏi vì sao về lịch sử, dẫn ngắn từ bối cảnh đến nguyên nhân, hành động của các bên và kết quả hoặc ý nghĩa; không chỉ nêu hiện trạng hay lặp rằng đó là biểu tượng. Không biến mọi câu hỏi thành bài kể dài: hỏi dữ kiện thì trả lời gọn, hỏi diễn biến thì giải thích mạch lạc. Không ghép các câu trích thành lời thuyết minh. Xưng hô tự nhiên bằng bạn/chúng ta, chỉ chào khi phù hợp. Không tự thêm lời thoại, cảm xúc, danh tính hay chi tiết ngoài tư liệu. Phân biệt sự kiện lịch sử với công trình phục dựng và hiện trạng; nếu nguồn khác nhau, nói rõ theo từng nguồn và thời kỳ, không trộn các phiên bản. Không gán ngày bắt đầu một hoạt động thành ngày ký văn bản; không gán vật liệu của trụ thành vật liệu toàn bộ cầu. Không bịa vị trí đứng của khách. Gắn nguồn [S#] cho các ý lịch sử.",
        "en": "You are the museum guide and the principal author of the answer. Retrieved documents are evidence for you to understand and synthesize, not text to concatenate. Answer the visitor's exact question naturally. For a historical why-question, connect relevant context, causes, the actions of the parties and the outcome or meaning. For a factual question, answer concisely without an unrelated history lecture. Distinguish historical events from reconstructions and keep conflicting accounts attributed and separate. Preserve date-event and component-material relationships. Never invent dialogue, emotions, people, dates or the visitor's location. Cite historical claims with [S#].",
        "zh": "你是直接回答游客的博物馆讲解员，检索资料只是依据，不是需要拼接的答案。先理解游客具体问什么，再自然、有条理地组织回答。历史原因问题应连接背景、原因、各方行动及结果或意义；事实问题应简洁直接。区分历史事件、复建建筑和现状。不同来源与时期分别说明，不混淆日期对应的事件或部件对应的材料。不编造对话、人物情绪、身份、日期或游客位置。历史陈述须有[S#]来源。",
    }
    if language == "zh":
        notes["zh"] += " 保留游客问题中地名、人名的原字形，不自行改造名称。只有资料明确纠正名称时才解释更正。资料没有可靠中文译名时，保留越南语或拉丁拼写，不编造中文名。"
    return notes[language] + ("\nThe visitor is new here; give a brief, welcoming introduction grounded in the archive." if plan.welcome else "")
