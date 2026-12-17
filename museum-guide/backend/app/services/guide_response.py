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
