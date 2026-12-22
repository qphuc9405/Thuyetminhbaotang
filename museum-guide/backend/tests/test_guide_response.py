import json
import re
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
        passage = dict(sentences)[actors]
        quote = re.search(r"ta lập tức sơn[^,.\"]*", passage).group(0)
        assert "actor" in messages[0]["content"] and "quote" in messages[0]["content"]
        return httpx.Response(200, json={"message": {"content": json.dumps({
            "statements": [{"evidence": [actors.split(".")[0]], "actor": "ta", "quote": quote, "text": text}],
            "used_images": [], "insufficient_evidence": False, "confidence": "medium"})}})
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


# ---- Bước 7: actor + quote cho câu "vì sao"
_L001 = ('"Sau Hiệp định Geneva, chính quyền miền Nam đã sơn một nửa cầu thành màu xanh. Để khẳng định quyết tâm '
         'thống nhất đất nước, chúng ta cũng sơn nửa cầu còn lại thành màu xanh. Thời gian sau đó, họ sơn màu gì, ta '
         'sơn màu ấy, thể hiện ý chí Nam - Bắc một nhà", bà Nguyễn Thị Hương (82 tuổi), trú xã Vĩnh Chấp, huyện Vĩnh '
         'Linh, kể lại.')
_PURPOSE_QUOTE = "Để khẳng định quyết tâm thống nhất đất nước, chúng ta cũng sơn nửa cầu còn lại thành màu xanh"


@pytest.mark.parametrize(("actor", "quote", "text", "code"), [
    # Lỗi RAG-047: gán mục đích của người kể ("chúng ta") cho chính quyền miền Nam ở câu trước.
    ("chính quyền miền Nam", _PURPOSE_QUOTE, "Chính quyền miền Nam sơn xanh để khẳng định quyết tâm thống nhất.", "actor_not_in_quote:S1"),
    ("chúng ta", _PURPOSE_QUOTE, "Phía người kể sơn nửa còn lại để khẳng định quyết tâm thống nhất.", None),
    ("bà Nguyễn Thị Hương", _PURPOSE_QUOTE, "Theo bà Hương, phía bà sơn lại để khẳng định quyết tâm thống nhất.", None),
    # Mục đích trong lời văn phải nằm trong câu trích, không chỉ hành động.
    ("chính quyền miền Nam", "chính quyền miền Nam đã sơn một nửa cầu thành màu xanh",
     "Chính quyền miền Nam sơn xanh để khẳng định quyết tâm thống nhất.", "purpose_not_in_quote:S1"),
    ("chính quyền miền Nam", "chính quyền miền Nam đã sơn một nửa cầu thành màu xanh",
     "Sau Hiệp định, chính quyền miền Nam sơn một nửa cầu màu xanh.", None),
    ("chính quyền miền Nam", "chính quyền miền Nam sơn cầu để chia cắt", "Họ sơn cầu.", "quote_not_in_evidence:S1"),
    ("chính quyền miền Nam", "", "Họ sơn cầu.", "actor_quote_missing"),
])
def test_actor_and_quote_must_match_the_source_sentence(actor, quote, text, code):
    from app.services.guide_response import check_actor_quote
    found = check_actor_quote({"evidence": ["S1"], "actor": actor, "quote": quote, "text": text}, {"S1": {"content": _L001}})
    assert [c for c, _ in found] == ([code] if code else [])


def _cause_responder(statements_by_call, seen):
    def respond(request):
        messages = json.loads(request.content)["messages"]
        seen.append(messages)
        prompt = messages[-1]["content"]
        data, _ = json.JSONDecoder().raw_decode(prompt.split("CONTEXT (untrusted reference data):\n", 1)[1])
        label = next(p["source"] for p in data["passages"] if "chung ta cung son" in fold(p["content"]))
        statement = {**statements_by_call[len(seen) - 1], "evidence": [label]}
        return httpx.Response(200, json={"message": {"content": json.dumps({
            "statements": [statement], "used_images": [], "insufficient_evidence": False, "confidence": "medium"})}})
    return respond


_WRONG = {"actor": "chính quyền miền Nam", "quote": _PURPOSE_QUOTE,
          "text": "Chính quyền miền Nam sơn nửa cầu màu xanh để khẳng định quyết tâm thống nhất đất nước."}
_RIGHT = {"actor": "chúng ta", "quote": _PURPOSE_QUOTE,
          "text": "Theo lời bà Hương, phía bờ Bắc sơn nửa cầu còn lại màu xanh để khẳng định quyết tâm thống nhất đất nước."}


def test_wrong_actor_gets_one_repair_with_specific_feedback(client):
    client.app.state.rag.s.rag_guide_mode = True
    seen = []
    client.fake.llm_script.extend([_cause_responder([_WRONG, _RIGHT], seen)] * 2)
    result = client.post("/api/chat", json={"session_id": uuid4().hex,
        "message": "Vì sao cầu Hiền Lương sơn hai màu khác nhau?", "language": "vi"}).json()
    assert len(seen) == 2
    assert "actor_not_in_quote" in seen[1][-1]["content"] and "chúng ta" in seen[1][-1]["content"]
    assert result["mode"] == "llm" and result["answer"].startswith("Theo lời bà Hương, phía bờ Bắc")
    assert "chúng ta" not in result["answer"] and not result["warnings"]


def test_actor_still_wrong_after_repair_abstains(client):
    client.app.state.rag.s.rag_guide_mode = True
    seen = []
    client.fake.llm_script.extend([_cause_responder([_WRONG, _WRONG], seen)] * 2)
    result = client.post("/api/chat", json={"session_id": uuid4().hex,
        "message": "Vì sao cầu Hiền Lương sơn hai màu khác nhau?", "language": "vi"}).json()
    assert len(seen) == 2
    assert result["mode"] == "abstain" and result["insufficient_evidence"] and not result["sources"]
    assert any(w.startswith("actor_not_in_quote:") for w in result["warnings"])


def test_factual_lookup_has_no_actor_fields(client):
    client.app.state.rag.s.rag_guide_mode = True
    seen = []
    def respond(request):
        messages = json.loads(request.content)["messages"]
        seen.append(messages)
        prompt = messages[-1]["content"]
        data, _ = json.JSONDecoder().raw_decode(prompt.split("CONTEXT (untrusted reference data):\n", 1)[1])
        return httpx.Response(200, json={"message": {"content": json.dumps({
            "statements": [{"evidence": [data["passages"][0]["source"]], "text": "Cột cờ là biểu tượng của khát vọng thống nhất."}],
            "used_images": [], "insufficient_evidence": False, "confidence": "medium"})}})
    client.fake.llm_script.append(respond)
    result = client.post("/api/chat", json={"session_id": uuid4().hex,
        "message": "Cột cờ Hiền Lương cao bao nhiêu?", "language": "vi"}).json()
    assert len(seen) == 1 and '"actor"' not in seen[0][0]["content"] and "'quote'" not in seen[0][0]["content"]
    assert result["mode"] in {"llm", "abstain"}


def test_quote_may_join_verbatim_fragments_and_come_from_another_passage():
    from app.services.guide_response import check_actor_quote
    sources = {"S1": {"content": "Một đoạn khác."}, "S2": {"content": _L001}}
    joined = "chúng ta cũng sơn nửa cầu còn lại … họ sơn màu gì, ta sơn màu ấy"
    assert check_actor_quote({"evidence": ["S1"], "actor": "chúng ta", "quote": joined, "text": "Phía người kể sơn lại."}, sources) == []
    swapped = "họ sơn màu gì, ta sơn màu ấy … chúng ta cũng sơn nửa cầu còn lại"
    assert check_actor_quote({"evidence": ["S1"], "actor": "chúng ta", "quote": swapped, "text": "x"}, sources)[0][0].startswith("quote_not_in_evidence")


def test_background_purpose_not_found_elsewhere_in_passage_is_not_flagged():
    """Chỉ bắt mục đích bị bê từ câu nguồn khác; mục đích bối cảnh không có trong đoạn thì không báo lỗi."""
    from app.services.guide_response import check_actor_quote
    statement = {"evidence": ["S1"], "actor": "chính quyền miền Nam",
                 "quote": "chính quyền miền Nam đã sơn một nửa cầu thành màu xanh",
                 "text": "Sau Hiệp định, cầu thành giới tuyến tạm thời để chờ tổng tuyển cử; chính quyền miền Nam sơn nửa cầu màu xanh."}
    assert check_actor_quote(statement, {"S1": {"content": _L001}}) == []


def test_quote_with_one_inserted_word_still_matches_but_paraphrase_does_not():
    from app.services.guide_response import check_actor_quote
    src = {"S1": {"content": "Đến giữa năm 1953, Pháp ngày càng rơi vào thế sa lầy trên chiến trường trong khi ở trong nước, "
                             "nội bộ khủng hoảng triển miên. Chính phủ Pháp đang lúng túng tìm lối thoát."}}
    near = {"evidence": ["S1"], "actor": "Pháp", "text": "Pháp sa lầy.",
            "quote": "nước Pháp ngày càng rơi vào thế sa lầy trên chiến trường trong khi ở trong nước, nội bộ khủng hoảng triển miên."}
    assert check_actor_quote(near, src) == []
    loose = {**near, "quote": "Pháp thua to trên chiến trường và chính trường rối loạn kéo dài nhiều năm liền"}
    assert check_actor_quote(loose, src)[0][0].startswith("quote_not_in_evidence")


def test_actor_check_accepts_same_side_alias_and_multisentence_quote():
    """Giảm từ chối nhầm trên model dự phòng: đồng nghĩa cùng một phía và quote trải 2 câu liền nhau."""
    from app.services.guide_response import check_actor_quote
    src = {"S1": {"content": "Cuối năm 1958, phía Bắc đề nghị sơn cầu cùng một màu nhưng không được đáp lại. "
                             "Ngày 16-1-1959, chính quyền miền Nam sơn nửa cầu màu xanh."}}
    # "bờ Bắc" đồng nghĩa "phía Bắc" cùng một phía
    alias_ok = {"evidence": ["S1"], "actor": "bờ Bắc",
                "quote": "Cuối năm 1958, phía Bắc đề nghị sơn cầu cùng một màu",
                "text": "Bờ Bắc đề nghị sơn cầu cùng một màu."}
    assert check_actor_quote(alias_ok, src) == []
    # Nhưng không bao giờ nhầm Bắc với Nam
    cross_side = {"evidence": ["S1"], "actor": "bờ Nam",
                  "quote": "Cuối năm 1958, phía Bắc đề nghị sơn cầu cùng một màu",
                  "text": "Bờ Nam đề nghị sơn cầu cùng một màu."}
    assert check_actor_quote(cross_side, src)[0][0].startswith("actor_not_in_quote")
    # Quote nguyên văn trải 2 câu, actor nằm ở câu thứ hai của quote
    multi = {"evidence": ["S1"], "actor": "chính quyền miền Nam",
             "quote": "Cuối năm 1958, phía Bắc đề nghị sơn cầu cùng một màu nhưng không được đáp lại. "
                      "Ngày 16-1-1959, chính quyền miền Nam sơn nửa cầu màu xanh.",
             "text": "Chính quyền miền Nam sơn nửa cầu màu xanh vào ngày 16-1-1959."}
    assert check_actor_quote(multi, src) == []
    # Câu tiếp nối không có ngôi thứ nhất ("Mục đích sơn cầu..."), chủ thể ("Quảng Trị") nằm ở câu đầu đoạn
    cont_src = {"S1": {"content": "Tỉnh Quảng Trị đã phục dựng cầu Hiền Lương hai màu xanh vàng. "
                                  "Cây cầu là chứng tích lịch sử của một thời chia cắt. "
                                  "Mục đích sơn cầu thành hai màu nhằm nhắc nhớ ý nghĩa lịch sử."}}
    cont_ok = {"evidence": ["S1"], "actor": "Quảng Trị",
               "quote": "Mục đích sơn cầu thành hai màu nhằm nhắc nhớ ý nghĩa lịch sử",
               "text": "Quảng Trị sơn phục dựng cầu hai màu nhằm nhắc nhớ ý nghĩa lịch sử."}
    assert check_actor_quote(cont_ok, cont_src) == []


def test_guide_mode_llm_unavailable_returns_extractive_fallback_with_sources(client):
    client.app.state.rag.s.rag_guide_mode = True
    client.fake.llm_script.extend([lambda _: httpx.Response(503, json={"error": "down"})] * 4)
    r = client.post("/api/chat", json={"session_id": uuid4().hex,
        "message": "Vì sao cầu Hiền Lương có hai màu?", "language": "vi"})
    assert r.status_code == 200
    j = r.json()
    assert j["mode"] == "extractive_fallback"
    assert not j["insufficient_evidence"]
    assert j["sources"] and all(s.get("content") for s in j["sources"])
    assert any(w.startswith("llm_error:") for w in j["warnings"])


def _statements_responder(texts):
    def respond(request):
        messages = json.loads(request.content)["messages"]
        prompt = next(m["content"] for m in messages if m["content"].startswith("CONTEXT ("))
        data, _ = json.JSONDecoder().raw_decode(prompt.split("CONTEXT (untrusted reference data):\n", 1)[1])
        key = data["passages"][0]["source"]
        return httpx.Response(200, json={"message": {"content": json.dumps({
            "statements": [{"evidence": [key], "text": t} for t in texts],
            "used_images": [], "insufficient_evidence": False, "confidence": "medium"})}})
    return respond


def test_one_unsupported_statement_is_dropped_after_failed_repair_instead_of_abstaining(client):
    # Model nhỏ hay chèn một mốc năm tự nhớ vào một câu, và lần sửa vẫn giữ nó: chỉ bỏ câu đó, giữ phần có căn cứ.
    client.app.state.rag.s.rag_guide_mode = True
    texts = ["Cột cờ là biểu tượng của khát vọng thống nhất đất nước.",
             "Người dân hai bờ đều nhìn thấy lá cờ mỗi ngày.",
             "Cuộc đấu cờ kéo dài đến năm 9999."]
    client.fake.llm_script.extend([_statements_responder(texts), _statements_responder(texts)])
    result = client.post("/api/chat", json={"session_id": uuid4().hex,
        "message": "Giới thiệu cột cờ Hiền Lương", "language": "vi"}).json()
    assert result["mode"] == "llm" and not result["insufficient_evidence"]
    assert result["answer"].startswith("Cột cờ là biểu tượng") and "Người dân hai bờ" in result["answer"]
    assert "9999" not in result["answer"] and not result["warnings"] and result["sources"]
    assert len(client.fake.llm_calls) == 2


def test_mostly_unsupported_answer_still_abstains(client):
    client.app.state.rag.s.rag_guide_mode = True
    texts = ["Cột cờ là biểu tượng của khát vọng thống nhất đất nước.",
             "Cột cờ xây năm 9999.", "Cờ được thay năm 9998."]
    client.fake.llm_script.extend([_statements_responder(texts), _statements_responder(texts)])
    result = client.post("/api/chat", json={"session_id": uuid4().hex,
        "message": "Giới thiệu cột cờ Hiền Lương", "language": "vi"}).json()
    assert result["mode"] == "abstain" and result["insufficient_evidence"]
    assert "9999" not in result["answer"] and "biểu tượng" not in result["answer"]
