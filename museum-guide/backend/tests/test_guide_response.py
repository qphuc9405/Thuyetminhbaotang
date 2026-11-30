import json
from uuid import uuid4

import httpx
import pytest

from app.services.guide_response import evidence_catalog, render_guide_response
from app.services.text_utils import fold


def test_statement_sources_are_rendered_without_assigning_extra_sources():
    sources = {"S1": {"content": "Bằng chứng thứ nhất."}, "S2": {"content": "Bằng chứng thứ hai."}, "S3": {"content": "Không được dùng."}}
    raw = {"statements": [{"evidence": ["S2.1"], "text": "Câu thứ nhất."},
                          {"evidence": ["S1.1", "S2.1"], "text": "Câu thứ hai."}],
           "used_images": [], "insufficient_evidence": False, "confidence": "medium"}
    result = json.loads(render_guide_response(raw, sources))
    assert result["answer"] == "Câu thứ nhất. [S2]\n\nCâu thứ hai. [S1][S2]"
    assert result["used_sources"] == ["S2", "S1"]
    assert evidence_catalog(sources)["S2.1"]["quote"] == sources["S2"]["content"]
    raw["statements"][0]["evidence"] = ["S99.1"]
    assert render_guide_response(raw, sources) is None


def test_unknown_sentence_ids_and_model_written_quotes_are_rejected():
    sources = {"S1": {"content": "Năm 1962 cột cờ cao 38,6 m."}, "S2": {"content": "Cầu có bảy nhịp."}}
    raw = {"statements": [{"evidence": ["S1.99"], "text": "Cầu có bảy nhịp."}], "insufficient_evidence": False}
    assert render_guide_response(raw, sources) is None
    raw["statements"][0]["evidence"] = ["S1.1"]
    assert render_guide_response(raw, sources) is not None
    raw["statements"][0]["evidence"] = [{"source": "S1", "quote": "Năm 1962 cột cờ cao 50 m."}]
    assert render_guide_response(raw, sources) is None


def test_empty_evidence_is_only_valid_for_abstention():
    assert render_guide_response({"statements": [], "insufficient_evidence": False}, {}) is None
    assert json.loads(render_guide_response({"statements": [], "insufficient_evidence": True}, {}))["insufficient_evidence"]


def test_causal_guide_calls_llm_with_background_and_actors_not_just_paint_colours(client):
    client.app.state.rag.s.rag_guide_mode = True
    text = "Hai màu gắn với sự chia cắt. Theo lời kể trong bài báo, phía Bắc tìm cách sơn cùng màu còn phía Nam sơn khác màu."
    def respond(request):
        messages = json.loads(request.content)["messages"]
        assert "TRUSTED ANSWER REQUIREMENTS" in messages[0]["content"]
        assert "EACH side" in messages[0]["content"]
        prompt = next(m["content"] for m in messages if m["content"].startswith("CONTEXT ("))
        data, _ = json.JSONDecoder().raw_decode(prompt.split("CONTEXT (untrusted reference data):\n", 1)[1])
        sentences = [(p["source"], p["content"]) for p in data["passages"]]
        actors = next(key for key, sentence in sentences if "ta lap tuc son" in fold(sentence))
        assert "ANSWER REQUIREMENTS" in prompt and "actions" in prompt
        assert any("gioi tuyen" in fold(sentence) or "hai mien" in fold(sentence) for _, sentence in sentences)
        assert any("nam - bac mot nha" in fold(sentence) for _, sentence in sentences)
        return httpx.Response(200, json={"message": {"content": json.dumps({
            "statements": [{"evidence": [actors.split(".")[0]], "text": text}], "used_images": [],
            "insufficient_evidence": False, "confidence": "medium"})}})
    client.fake.llm_script.extend([respond, respond])
    result = client.post("/api/chat", json={"message": "Vì sao cầu Hiền Lương sơn hai màu khác nhau?", "language": "vi"}).json()
    assert result["mode"] == "llm" and result["answer"].startswith(text)
    assert len(client.fake.llm_calls) == 1


def test_short_quote_can_cite_facts_in_same_full_passage(client):
    client.app.state.rag.s.rag_guide_mode = True
    def respond(request):
        context = json.loads(request.content)["messages"][-1]["content"]
        data, _ = json.JSONDecoder().raw_decode(context.split("CONTEXT (untrusted reference data):\n", 1)[1])
        passage = data["passages"][0]["content"]
        content = {"statements": [{"evidence": ["S1"],
                    "text": passage}],
                   "used_images": [], "insufficient_evidence": False, "confidence": "medium"}
        return httpx.Response(200, json={"message": {"content": json.dumps(content)}})
    client.fake.llm_script.append(respond)
    result = client.post("/api/chat", json={"message": "Giới thiệu cột cờ Hiền Lương", "language": "vi"}).json()
    assert result["mode"] == "llm" and not result["insufficient_evidence"]
    assert result["answer"].endswith("[S1]")
    assert result["sources"][0]["label"] == "S1"
    body = client.fake.llm_calls[-1]["body"]
    assert "format" not in body  # Cloud uses a prompt contract, not API structured outputs.
    assert '"statements"' in body["messages"][0]["content"]


def test_factual_lookup_rejects_unsupported_model_fact_instead_of_substituting_a_quote(client):
    client.app.state.rag.s.rag_guide_mode = True
    def respond(request):
        context = json.loads(request.content)["messages"][-1]["content"]
        data, _ = json.JSONDecoder().raw_decode(context.split("CONTEXT (untrusted reference data):\n", 1)[1])
        key = data["passages"][0]["source"]
        return httpx.Response(200, json={"message": {"content": json.dumps({
            "statements": [{"evidence": [key], "text": "Biên bản được ký năm 9999."}],
            "used_images": [], "insufficient_evidence": False, "confidence": "high"})}})
    client.fake.llm_script.append(respond)
    result = client.post("/api/chat", json={"message": "Cột cờ Hiền Lương cao bao nhiêu?", "language": "vi"}).json()
    assert result["mode"] == "abstain" and result["insufficient_evidence"]
    assert "9999" not in result["answer"] and not result["sources"]
    assert len(client.fake.llm_calls) == 2


def test_numeric_error_gets_one_model_repair_and_keeps_rewritten_prose(client):
    client.app.state.rag.s.rag_guide_mode = True
    def respond(request):
        messages = json.loads(request.content)["messages"]
        prompt = next(m["content"] for m in messages if m["content"].startswith("CONTEXT ("))
        data, _ = json.JSONDecoder().raw_decode(prompt.split("CONTEXT (untrusted reference data):\n", 1)[1])
        repaired = "ungrounded_years:9999" in messages[-1]["content"]
        if repaired:
            assert not any(m["role"] == "assistant" for m in messages)
            assert '"9999": []' in messages[-1]["content"]
        text = "Cột cờ là biểu tượng của khát vọng thống nhất đất nước." if repaired else "Cột cờ xây năm 9999."
        return httpx.Response(200, json={"message": {"content": json.dumps({
            "statements": [{"evidence": [data["passages"][0]["source"]], "text": text}],
            "used_images": [], "insufficient_evidence": False, "confidence": "medium"})}})
    client.fake.llm_script.extend([respond, respond])
    result = client.post("/api/chat", json={"session_id": uuid4().hex,
        "message": "Giới thiệu cột cờ Hiền Lương", "language": "vi"}).json()
    assert result["mode"] == "llm" and result["answer"].startswith("Cột cờ là biểu tượng")
    assert len(client.fake.llm_calls) == 2 and not result["warnings"]


@pytest.mark.parametrize("question,text", [
    ("Cầu Hiền Lương năm 1952 làm bằng vật liệu gì?", "Cầu dùng các vật liệu khác nhau cho từng bộ phận: trụ bê tông, nhịp thép và mặt gỗ."),
    ("Ảnh IMG043 cho thấy hoạt động gì?", "Bạn có thể thấy một phụ nữ đứng trước micro và cầm giấy; chỉ từ hình ảnh này thì chưa thể khẳng định tên người."),
    ("Bến đò B Tùng Luật có phải cầu Hiền Lương không?", "Không bạn nhé. Bến đò B Tùng Luật là một địa điểm khác với cầu Hiền Lương."),
])
def test_facts_images_and_scoped_questions_keep_model_authored_prose(client, question, text):
    client.app.state.rag.s.rag_guide_mode = True
    if "IMG043" in question:
        # The legacy test archive predates the production image cards.
        from app.services.retrieval_service import RetrievalIndex
        rag = client.app.state.rag
        card = {**rag.index.chunks[0], "chunk_id": "IMAGE-CARD-IMG043", "source_type": "ARCHIVAL_PHOTO",
                "content": "Ảnh IMG043: một phụ nữ trước micro, cầm giấy. Chưa xác nhận danh tính.",
                "image_ids": ["IMG043"], "verification_status": "visual_metadata_attributed"}
        card["folded"] = fold(card["content"])
        rag.index = RetrievalIndex([*rag.index.chunks, card])
    def respond(request):
        prompt = next(m["content"] for m in json.loads(request.content)["messages"] if m["content"].startswith("CONTEXT ("))
        data, _ = json.JSONDecoder().raw_decode(prompt.split("CONTEXT (untrusted reference data):\n", 1)[1])
        key = data["passages"][0]["source"]
        return httpx.Response(200, json={"message": {"content": json.dumps({
            "statements": [{"evidence": [key], "text": text}], "used_images": [],
            "insufficient_evidence": False, "confidence": "medium"})}})
    client.fake.llm_script.extend([respond, respond])
    result = client.post("/api/chat", json={"message": question, "language": "vi"}).json()
    assert client.fake.llm_calls and result["mode"] == "llm"
    assert result["answer"].startswith(text)


def test_model_inline_labels_are_canonicalized_to_selected_evidence():
    sources = {"S1": {"content": "Một sự kiện."}, "S2": {"content": "Một sự kiện khác."}}
    value = {"statements": [{"text": "Lời model tự viết. [S1, S2]", "evidence": ["S1"]}],
             "used_images": [], "insufficient_evidence": False, "confidence": "medium"}
    result = json.loads(render_guide_response(value, sources))
    assert result["answer"] == "Lời model tự viết. [S1]"
    assert result["used_sources"] == ["S1"]
    value["statements"][0]["text"] = "Dữ kiện với mã bịa. [S1, S99]"
    assert render_guide_response(value, sources) is None


def test_only_complete_model_sentences_can_recover_a_missing_root_brace():
    from app.services.context_builder import BuiltContext
    from app.services.rag_service import validate_guide_output
    ctx = BuiltContext("", {"S1": {"content": "Cột cờ gắn với khát vọng thống nhất."}}, {}, False, [])
    raw = '{"statements":[{"text":"Cột cờ gắn với khát vọng thống nhất.","evidence":["S1"]}],"used_images":[]'
    checked = validate_guide_output(raw, ctx, "Ý nghĩa cột cờ?", "vi")
    assert checked[0]["json_frame_closed"] and not checked[0]["insufficient_evidence"]
    assert checked[0]["answer"] == "Cột cờ gắn với khát vọng thống nhất. [S1]"
    assert validate_guide_output('{"statements":[{"text":"Câu còn dang dở', ctx, "Cột cờ?", "vi") is None
