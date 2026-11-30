"""Focus a dated factual lookup without mixing adjacent generations of an object."""
import re

from .text_utils import split_sentences
from .text_utils import fold

YEAR = re.compile(r"\b(?:18|19|20)\d{2}\b")


def source_language_annotations(content):
    """Expose clause relationships verbatim; do not write an answer or add facts."""
    notes = []
    for sentence in split_sentences(content):
        sentence = sentence.strip(' "“”')
        purpose = re.match(r"(?:Để|Nhằm)\s+([^,\n]+),\s*(.+)", sentence, re.I)
        if purpose:
            notes.append({"relation": "purpose_belongs_to_main_clause_actor_only",
                          "purpose_clause": purpose[1], "main_clause": purpose[2]})
        counteraction = re.search(r"\bHễ\s+([^,\n]+),\s*([^\n\"”]+)", sentence, re.I)
        if counteraction:
            notes.append({"relation": "condition_and_counteraction_repeated",
                          "condition": counteraction[1], "response": counteraction[2]})
        intention = re.search(r"\bvới ý đồ\s+(.+)", sentence, re.I)
        if intention:
            notes.append({"relation": "described_intention_not_an_accomplished_event",
                          "intended_action": intention[1], "source_sentence": sentence})
        if re.match(r"Thế nhưng\b", sentence, re.I):
            notes.append({"relation": "contrast_with_previous_sentence_not_its_cause",
                          "source_sentence": sentence})
    return notes[:6]


def focus_dated_passage(chunk, years):
    if len(years) != 1 or chunk.get("source_type") == "CURATOR_NOTE":
        return chunk
    requested = years[0]
    sentences = split_sentences(chunk["content"])
    if len(set(YEAR.findall(chunk["content"]))) < 2:
        return chunk
    # Multi-year statements and ranges require their full comparison context.
    if any(len(set(YEAR.findall(sentence))) > 1 for sentence in sentences):
        return chunk
    selected, active = [], False
    for sentence in sentences:
        dates = YEAR.findall(sentence)
        if dates:
            active = requested in dates
        if active:
            selected.append(sentence)
    if not selected:
        return chunk
    return {**chunk, "content": " ".join(selected)}


def material_evidence(question, source_map, years):
    """Quote structural descriptions instead of letting an LLM swap component roles."""
    query = fold(question)
    if not re.search(r"vat lieu|lam bang(?! cach)", query) or len(years) > 1:
        return []
    spans = "nhip" in query
    candidates = []
    for label, chunk in source_map.items():
        body = chunk["content"]
        text = fold(body)
        if chunk.get("source_type") == "CURATOR_NOTE" or len(body) > 1400:
            continue
        if years and years[0] not in YEAR.findall(body):
            continue
        materials = set(re.findall(r"\b(?:be tong|thep|go|sat|gach)\b|\bbang da\b", text))
        roles = set(re.findall(r"\b(?:tru|than|mat|lan can|dam|mai|tuong)\b", text))
        if not materials or not roles or (spans and not re.search(r"\d+\s+nhip", text)):
            continue
        span_material = spans and any("nhip" in fold(sentence)
            and re.search(r"lam bang|than.*thep", fold(sentence)) for sentence in split_sentences(body))
        candidates.append((len(materials) + len(roles) + 2 * span_material, label, chunk))
    if not candidates:
        return []
    _, label, chunk = max(candidates, key=lambda row: row[0])
    return [(label, f"Theo {chunk['source_title']}: {chunk['content']}")]


def dated_comparison_evidence(question, source_map, years):
    """Keep independently dated, verified statements distinct in factual comparisons."""
    query = fold(question)
    if len(years) != 2 or not re.search(r"\bhay\b|so voi|so sanh", query):
        return []
    subject = "cot co" if "cot co" in query else "cau" if "cau" in query else None
    if not subject:
        return []
    result = []
    for year in years:
        found = None
        for label, chunk in source_map.items():
            if chunk.get("verification_status") != "reviewed_verified":
                continue
            for sentence in split_sentences(chunk["content"]):
                if set(YEAR.findall(sentence)) == {year} and subject in fold(sentence):
                    found = (label, sentence)
                    break
            if found:
                break
        if found is None:
            return []
        result.append(found)
    return result
