"""Xếp tư liệu đã duyệt theo nội dung khách hỏi và vị trí trên tuyến tham quan."""
from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from ..core.security import looks_like_injection
from .answer_profiles import intent
from .glossary import match_groups
from .retrieval_service import STOP, Hit, RetrievalIndex
from .text_utils import fold, tokenize
from .visit_context import VisitScope

_YEAR = re.compile(r"(?<!\d)(?:18|19|20)\d{2}(?!\d)")
_PERIOD = re.compile(r"\b(?:truoc|sau|tu nam|cho den|giai doan|khoang|before|after|since|between|period)\b|之前|之后|以来|期间")
# Dấu hiệu trong đoạn phải thuộc loại dữ kiện được hỏi, kể cả khi đoạn dùng từ khác khách.
_ASPECTS = tuple((re.compile(question), re.compile(evidence)) for question, evidence in (
    (r"\b(?:chat lieu|vat lieu|lam bang|tac bang|duc tu|xay bang|tao tu|material|made (?:of|from))\b|材料|制成",
     r"\b(?:lam bang|tao tu|duc bang|da xanh|be tong|khung thep|bang (?:da|go|dong|sat|thep)|made (?:of|from)|stone|timber|steel|concrete|bronze)\b|材料|青石|钢|木|混凝土|铜"),
    (r"\b(?:lan dau(?: tien)?|som nhat|dau tien|first|earliest)\b|最早|首次|第一次",
     r"\b(?:lan dau(?: tien)?|som nhat|dau tien|mot lan bac cau|truoc nhieu lan|first|earliest|early bridges?|earlier crossing)\b|最早|早期|首次|第一次"),
    (r"\b(?:duoc xay|xay dung|duoc bac|bac cau|built|constructed|construction)\b|建造|架桥",
     r"\b(?:xay dung|duoc xay|bac cau|cau sat do|bridge project|built|construct\w*)\b|建造|修建|架桥"),
    (r"\b(?:co phai.{0,30}(?:goc|nguyen ban)|cau goc|ban goc|original|replica|phuc dung)\b|原件|原桥|复建",
     r"\b(?:phuc dung|tai tao|cau goc|ban goc|replica|reconstruct\w*|restor\w*|original)\b|原件|原桥|复建"),
    (r"\b(?:dieu kien|giay to|cho phep|di qua.{0,20}can|required|permission)\b|条件|许可",
     r"\b(?:cho phep|giay phep|phai duoc|permission|permit|authorization)\b|许可|批准"),
    (r"\b(?:cao|dai|rong|sau) (?:nhat|bao nhieu|may met)|\bhow (?:high|tall|long|wide|deep)\b|多高|多宽|多长|多深",
     r"\d[\d.,]*\s*(?:km|met(?:ers?|res?)?|m)(?![\w²])|\d\s*(?:米|公里)"),
))
_NAME_PREFIX = {"ông", "bà", "cụ", "chị", "anh", "tướng", "mrs", "mr", "ms"}
_NAME_EXCLUSIONS = {"báo", "theo", "đài", "cục", "sông", "cầu", "đồn", "nhà", "bảo", "tỉnh", "việt", "hiền", "bến"}


def _mentions_person(text: str) -> bool:
    if re.search(r"(?:由|名叫|名为)[一-鿿]{2,8}", text):
        return True
    words = re.findall(r"[^\W\d_]+|[^\s\w]", text)
    for first, second, third in zip(words, words[1:], words[2:]):
        if first.casefold() in _NAME_PREFIX and second[0].isupper() and third[0].isupper():
            return True
        if (first[0].isupper() and second[0].isupper() and third[0].isupper()
                and first.casefold() not in _NAME_EXCLUSIONS):
            return True
    return False


@dataclass(frozen=True)
class ReferenceMatch:
    chunk: dict
    hit: Hit
    answers_requested_aspects: int
    concepts: int
    match_weight: float


def reference_chunks(index: RetrievalIndex, question: str, query: str, language: str, *,
                     scopes: list[VisitScope], anchored: bool, years: tuple[str, ...],
                     gate: Callable[[list[Hit], dict], bool]) -> list[dict]:
    folded_question = fold(question)
    question_intent = intent(question)
    aspects = [evidence for pattern, evidence in _ASPECTS if pattern.search(folded_question)]
    concepts = [aliases for key, aliases in match_groups(question) if key not in index.WEAK_GROUPS]
    question_terms = set(tokenize(folded_question)) - STOP
    subject_words = {word for aliases in concepts for alias in aliases if alias in folded_question
                     for word in tokenize(alias)}
    person_terms = question_terms - subject_words
    person = question_intent == "person"
    needs_aspect = bool(aspects or person)
    # Một năm được hỏi đích danh là mốc cần đối chiếu. Câu hỏi trước/sau
    # một mốc cần cả tư liệu ở những năm lân cận.
    required_year = (years[0] if len(years) == 1 and not _PERIOD.search(folded_question)
                     and question_intent in {"event", "time", "person", "architecture", "lookup"} else None)
    scoped_ids = frozenset().union(*(scope.chunk_ids for scope in scopes))
    anchor_ids = None
    if anchored:
        anchor_ids = (scopes[0].anchor_ids or scopes[0].chunk_ids) if scopes else frozenset()
        if not anchor_ids:
            return []

    target_zones = {scope.ids.zone_id for scope in scopes}

    def candidates(language_filter: str | None, restrict_ids: frozenset[str] | None = None) -> list[ReferenceMatch]:
        hits, qp = index.search(query, k=24, flt={"language": language_filter} if language_filter else None,
                                boost_ids=scoped_ids, restrict_ids=restrict_ids, focus=question_intent)
        if qp.get("unknown_entities"):
            return []
        matches = []
        for hit in hits:
            chunk = index.chunk(hit.chunk_id)
            if chunk.get("verification_status") != "reviewed_verified" or looks_like_injection(chunk["content"]):
                continue
            body = chunk["content"]
            locator = " ".join(chunk.get(key) or "" for key in ("section", "event_date"))
            if required_year and required_year not in _YEAR.findall(f"{locator} {body}"):
                continue
            text = fold(f"{locator} {body}")
            body_words = set(tokenize(text))
            person_match = person and (not person_terms or bool(person_terms & body_words)) and _mentions_person(body)
            matched = sum(bool(pattern.search(text)) for pattern in aspects) + int(person_match)
            matched_concepts = sum(any(alias in text for alias in aliases) for aliases in concepts)
            matched_words = question_terms & body_words
            match_weight = sum(index.bm25.idf.get(word, 0.0) for word in sorted(matched_words))
            in_scope = hit.chunk_id in scoped_ids
            # Đoạn thuộc đúng khu theo danh mục không cần lặp lại tên khu trong nội dung.
            direct_scoped = in_scope and (anchored or chunk.get("zone_id") in target_zones) and matched
            if direct_scoped or (in_scope and hit.coverage >= 0.40) or gate([hit], qp):
                matches.append(ReferenceMatch(chunk, hit, matched, matched_concepts, match_weight))
        return matches

    pool = candidates(language, anchor_ids)
    if scoped_ids and not anchored and needs_aspect and not any(
            match.chunk.get("zone_id") in target_zones and match.answers_requested_aspects for match in pool):
        scoped = candidates(language, scoped_ids)
        found = {match.hit.chunk_id for match in pool}
        pool.extend(match for match in scoped if match.hit.chunk_id not in found)
    if not pool or (needs_aspect and not any(match.answers_requested_aspects for match in pool)):
        # Văn kiện gốc và kho cũ có thể chỉ có tư liệu ở ngôn ngữ khác.
        other = candidates(None, anchor_ids)
        found = {match.hit.chunk_id for match in pool}
        pool.extend(match for match in other if match.hit.chunk_id not in found)

    def relevance(match: ReferenceMatch):
        hit = match.hit
        return (match.answers_requested_aspects, match.concepts, hit.chunk_id in scoped_ids,
                match.chunk["language"] == language, hit.score + match.match_weight / 35)

    pool.sort(key=relevance, reverse=True)
    if not pool:
        return []
    if needs_aspect and pool[0].answers_requested_aspects and len(scopes) < 2:
        pool = [match for match in pool if match.answers_requested_aspects]
    if len(scopes) > 1:
        # Khi so sánh, dành chỗ cho tư liệu ở mỗi phía có ứng viên phù hợp.
        primary = {match.hit.chunk_id: match for scope in scopes
                   if (match := next((row for row in pool if row.hit.chunk_id in scope.anchor_ids), None))}
        pool = [*primary.values(), *(match for match in pool if match.hit.chunk_id not in primary)]
    return [match.chunk for match in pool]
