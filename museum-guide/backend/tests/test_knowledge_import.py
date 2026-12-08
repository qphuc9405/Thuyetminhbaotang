from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import zipfile
from contextlib import closing
from pathlib import Path

import httpx
import pymupdf
import pytest
from fastapi.testclient import TestClient

from app.config import ROOT, Settings
from app.database import import_store as store, models as M
from app.database.repository import load_chunks
from app.knowledge_import import main
from app.main import create_app
from app.services import document_import as extraction, embedding_service as vectors
from app.services.llm_service import LLMService
from app.services.retrieval_service import create_retrieval

SAMPLE = "Sổ kiểm kê màu Aureolin ghi mã BHT-9405. Hiện vật Aureolin trong hồ sơ thử nghiệm được lưu tại tủ số 47."
QUERY = "Hiện vật Aureolin BHT-9405 được lưu tại tủ số mấy?"


@pytest.fixture
def archive(tmp_path):
    original = ROOT / "data/museum.db"
    copy = tmp_path / "catalog.db"
    with closing(sqlite3.connect(original.as_uri() + "?mode=ro", uri=True)) as source, closing(sqlite3.connect(copy)) as target:
        source.backup(target)
    return copy


def document(path: Path, text: str = SAMPLE):
    path.write_text(json.dumps({
        "metadata": {"key": "aureolin-sample", "title": "Sổ kiểm kê thử nghiệm Aureolin", "author": "Tổ thử nghiệm",
                     "publisher": "Kho mẫu", "origin": "Dữ liệu mô phỏng", "language": "vi",
                     "zone_id": "museum", "topic_id": "topic-1", "item_id": "hiep-dinh"},
        "sections": [{"title": "Vị trí lưu trữ", "printed_page": 12, "text": text}],
    }, ensure_ascii=False))
    return path


def parse(path):
    return extraction.parse(path, extraction.read_input(path, 240), 240)


def snapshot(path):
    with closing(sqlite3.connect(path)) as db:
        return {table: db.execute(f"SELECT * FROM {table}").fetchall()
                for table in ("sources", "chunks", "chapters", "topics", "pages", "images", "events", "relations",
                              "chat_messages", "narrations")}


def test_text_and_markdown_chunking_is_structural_and_bounded(tmp_path):
    md = tmp_path / "sample.md"
    md.write_text("# Tiêu đề\n\n## Mục một\n\n" + "Đây là đoạn văn kiểm tra trường hợp câu rất dài " * 20
                  + "\n\n## Mục hai\n\n" + SAMPLE, encoding="utf-8")
    parsed = parse(md)
    assert parsed.metadata.title == "Tiêu đề"
    assert [c.section for c in parsed.chunks][-1] == "Tiêu đề / Mục hai"
    assert all(0 < len(c.text) <= 240 and c.printed_page is None for c in parsed.chunks)
    assert any(c.text == SAMPLE for c in parsed.chunks)
    txt = tmp_path / "sample.txt"
    txt.write_text("Chương I: Nội dung\n\n" + SAMPLE + "\fMột trang thứ hai có dấu tiếng Việt", encoding="utf-8")
    assert [(c.section, c.printed_page) for c in parse(txt).chunks] == [("Chương I: Nội dung", 1), ("Chương I: Nội dung", 2)]


def test_docx_styles_tables_and_metadata_without_fake_pages(tmp_path):
    path = tmp_path / "file.docx"
    w = extraction.W[1:-1]
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", f'<w:document xmlns:w="{w}"><w:body>'
                   '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Kiểm kê</w:t></w:r></w:p>'
                   f'<w:p><w:r><w:t>{SAMPLE}</w:t></w:r></w:p>'
                   '<w:tbl><w:tr><w:tc><w:p><w:r><w:t>Mã</w:t></w:r></w:p></w:tc>'
                   '<w:tc><w:p><w:r><w:t>BHT-9405</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>')
        z.writestr("docProps/core.xml", '<p xmlns:dc="http://purl.org/dc/elements/1.1/">'
                   '<dc:title>Sổ tay</dc:title><dc:creator>Tác giả thử</dc:creator></p>')
    parsed = parse(path)
    assert parsed.metadata.title == "Sổ tay"
    assert parsed.metadata.author == "Tác giả thử"
    assert parsed.chunks[0].section == "Kiểm kê"
    assert "Mã | BHT-9405" in parsed.chunks[0].text
    assert parsed.chunks[0].printed_page is None


def test_mixed_pdf_uses_text_layer_ocr_and_physical_pages(tmp_path, monkeypatch):
    path = tmp_path / "mixed.pdf"
    with pymupdf.open() as pdf:
        pdf.new_page().insert_text((30, 70), "A good native PDF text layer with a full sentence for this test.")
        img = pymupdf.Pixmap(pymupdf.csGRAY, pymupdf.IRect(0, 0, 24, 24), False)
        img.clear_with(125)
        scan = pdf.new_page()
        scan.insert_image(scan.rect, pixmap=img)
        scan.insert_text((30, 70), "Badge")  # a scan can have a short selectable overlay
        pdf.new_page()
        pdf.set_toc([[1, "Tư liệu thử", 1]])
        pdf.set_metadata({"title": "PDF thử", "author": "Nhóm thử nghiệm"})
        pdf.save(path)
    calls = []

    def ocr(page, language):
        calls.append((page.number, language))
        return SAMPLE

    monkeypatch.setattr(extraction, "_ocr_page", ocr)
    path.with_name("mixed.pdf.meta.json").write_text('{"first_printed_page": 11, "language": "vi"}')
    parsed = parse(path)
    assert calls == [(1, "vie")]
    assert [p["method"] for p in parsed.pages] == ["text_layer", "ocr", "blank"]
    assert [(c.pdf_page, c.printed_page, c.section) for c in parsed.chunks] == [(1, 11, "Tư liệu thử"), (2, 12, "Tư liệu thử")]
    assert parsed.metadata.author == "Nhóm thử nghiệm"


def test_import_rejects_mismatched_visit_scope_and_curated_original(archive, tmp_path, capsys):
    path = document(tmp_path / "sample.json")
    payload = json.loads(path.read_text())
    payload["metadata"]["topic_id"] = "topic-2"
    path.write_text(json.dumps(payload))
    before = archive.read_bytes()
    assert main(["--db", str(archive), "check", str(path)]) == 1
    assert "museum/topic-2/hiep-dinh" in capsys.readouterr().err
    assert main(["--db", str(archive), "import", str(path), "--apply"]) == 1
    assert archive.read_bytes() == before

    original = ROOT / "data/raw/supplement_docs/01abc224-attachment.txt"
    assert main(["--db", str(archive), "check", str(original)]) == 1
    assert "đã có mã nguồn" in capsys.readouterr().err


def test_preview_is_read_only_and_import_is_idempotent(archive, tmp_path, capsys):
    path = document(tmp_path / "sample.json")
    before_hash = hashlib.sha256(archive.read_bytes()).hexdigest()
    assert main(["--db", str(archive), "check", str(path)]) == 0
    assert json.loads(capsys.readouterr().out)["would_write"] == 1
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == before_hash
    assert not list(tmp_path.glob("*.kb-backups"))
    with pytest.raises(SystemExit):
        main(["--db", str(archive), "import", str(path)])
    new_copy = tmp_path / "copy.json"
    new_copy.write_bytes(path.read_bytes())
    backups = tmp_path / "backups"
    report = store.import_files(archive, [path, new_copy], 900, backups)
    source_id = report["documents"][0]["source_id"]
    assert report["sources_added"] == report["chunks_added"] == 1
    assert report["files"][1]["action"] == "duplicate"
    assert snapshot(Path(report["backup"]))["chunks"] == snapshot(ROOT / "data/museum.db")["chunks"]
    assert Path(report["backup"]).stat().st_mode & 0o777 == 0o600
    assert store.import_files(archive, [path, new_copy], 900, backups)["batch_id"] is None
    assert len(list(backups.glob("*.sqlite3"))) == 1
    with store.read_store(archive) as db:
        row, source = store.get_document(db, source_id)
        assert row.details["origin"] == "Dữ liệu mô phỏng"
        assert source.publisher == "Kho mẫu" and source.verification_status == store.PENDING
        assert source_id not in {c["source_id"] for c in load_chunks(db)}


def test_update_withdraw_and_rollback_preserve_the_original_archive(archive, tmp_path):
    original = snapshot(archive)
    path = document(tmp_path / "old.json")
    backups = tmp_path / "bk"
    first = store.import_files(archive, [path], 900, backups)
    source = first["documents"][0]["source_id"]
    review = store.set_review(archive, source, store.APPROVED, "người duyệt thử", "", backups)
    renamed = document(tmp_path / "renamed.json", SAMPLE.replace("47", "75"))
    update = store.import_files(archive, [renamed], 900, backups)
    assert update["documents"][0]["source_id"] == source
    assert (update["sources_updated"], update["chunks_added"], update["chunks_retired"]) == (1, 1, 1)
    with store.read_store(archive) as db:
        assert not [c for c in load_chunks(db) if c["source_id"] == source]
    with pytest.raises(ValueError, match="lô gần nhất"):
        store.rollback_batch(archive, first["batch_id"], backups)
    store.rollback_batch(archive, update["batch_id"], backups)
    with store.read_store(archive) as db:
        assert [c["content"] for c in load_chunks(db) if c["source_id"] == source] == [SAMPLE]
    withdrawn = store.set_review(archive, source, store.WITHDRAWN, "người duyệt thử", "rút bản mẫu", backups)
    with store.read_store(archive) as db:
        assert not [c for c in load_chunks(db) if c["source_id"] == source]
        assert store.get_document(db, source)[1].verification_status == store.WITHDRAWN
    for run in (withdrawn, review, first):
        store.rollback_batch(archive, run["batch_id"], backups)
    assert snapshot(archive) == original


def test_invalid_file_aborts_batch_and_relations_block_destructive_rollback(archive, tmp_path):
    path = document(tmp_path / "good.json")
    bad = tmp_path / "bad.json"
    bad.write_text('{"metadata":{"review_status":"approved"},"text":"Dữ liệu thử nghiệm."}')
    before = snapshot(archive)
    with pytest.raises(ValueError):
        store.import_files(archive, [path, bad], 900, tmp_path / "backups")
    assert snapshot(archive) == before
    report = store.import_files(archive, [path], 900, tmp_path / "backups")
    sid = report["documents"][0]["source_id"]
    with store.write_store(archive) as db:
        doc, _ = store.get_document(db, sid)
        db.add(M.Relation(from_type="image", from_id="IMG001", to_type="chunk", to_id=doc.chunk_ids[0],
                          relation="test_link", basis="test"))
    linked = snapshot(archive)
    with pytest.raises(ValueError, match="liên kết"):
        store.rollback_batch(archive, report["batch_id"], tmp_path / "backups")
    assert snapshot(archive) == linked


def test_imported_source_is_retrieved_and_cited_through_fastapi(archive, tmp_path):
    backups = tmp_path / "backups"
    report = store.import_files(archive, [document(tmp_path / "sample.json")], 900, backups)
    source = report["documents"][0]["source_id"]
    settings = Settings(_env_file=None, rag_guide_mode=False, offline_mode=True, embedding_backend="tfidf", rag_retrieval_mode="sparse",
                        rag_rerank_enabled=False, local_fast_mode=True, database_url=f"sqlite:///{archive}",
                        runtime_db_path=tmp_path / "state.db", ollama_host="http://127.0.0.1:11434",
                        ollama_model="qwen2.5:3b")
    with store.read_store(archive) as db:
        before = create_retrieval(settings, load_chunks(db))
        assert source not in {before.chunk(h.chunk_id)["source_id"] for h in before.search(QUERY)[0]}
    store.set_review(archive, source, store.APPROVED, "người duyệt thử", "", backups)

    def model(request):
        if request.url.path.endswith("/show"):
            return httpx.Response(200, json={"model_info": {"general.architecture": "qwen2"}})
        prompt = "\n".join(m["content"] for m in json.loads(request.content)["messages"])
        match = re.search(r"\[(S\d+)\].*Sổ kiểm kê thử nghiệm Aureolin.*tr\.12.*Vị trí lưu trữ", prompt)
        assert match, prompt
        label = match[1]
        return httpx.Response(200, json={"message": {"content": json.dumps({
            "answer": f"Theo sổ kiểm kê, hiện vật nằm tại tủ số 47. [{label}]",
            "used_sources": [label], "used_images": [], "confidence": "high", "insufficient_evidence": False,
        })}})

    llm = LLMService(settings, transport=httpx.MockTransport(model))
    with TestClient(create_app(settings, llm=llm)) as api:
        search = api.get("/api/search", params={"q": QUERY}).json()
        assert search["results"][0]["source_id"] == source
        assert search["results"][0]["section"] == "Vị trí lưu trữ"
        result = api.post("/api/chat", json={
            "session_id": "kb-integration-test", "message": QUERY, "language": "vi",
            "context": {"zone_id": "museum", "topic_id": "topic-1", "item_id": "hiep-dinh"},
        }).json()
        assert result["mode"] == "llm" and "tủ số 47" in result["answer"]
        assert any(s["source_id"] == source and s["cited"] and s["printed_page"] == 12
                   and s["section"] == "Vị trí lưu trữ" for s in result["sources"])


def test_enrich_existing_source_with_scoped_sections_and_rollback(archive, tmp_path):
    url = "https://dsvh.gov.vn/di-tich-lich-su-doi-bo-hien-luong-ben-hai-2974"
    backups = tmp_path / "backups"
    before = snapshot(archive)
    path = tmp_path / "scoped.json"
    path.write_text(json.dumps({
        "metadata": {"key": "scoped-test", "title": "Hồ sơ thử nghiệm", "url": url,
                     "existing_source_id": "WEB006", "accessed_at": "2026-11-24",
                     "section_scopes": {
                         "Mục thử I": {"zone_id": "bridge", "area_id": "cau"},
                         "Mục thử II": {"zone_id": "museum", "topic_id": "topic-3",
                                        "item_id": "do-du-kich", "area_id": "ben_do"},
                     }},
        "sections": [{"title": "Mục thử I", "pdf_page": 3, "text": SAMPLE},
                     {"title": "Mục thử II", "text": "Tư liệu khác về bến đò thử nghiệm Aureolin."}],
    }), encoding="utf-8")
    report = store.import_files(archive, [path], 900, backups)
    assert report["files"][0]["action"] == "enrich"
    with store.read_store(archive) as db:
        assert not any(c["source_id"] == "WEB006" for c in load_chunks(db))
    approval = store.set_review(archive, "WEB006", store.APPROVED, "Thử nghiệm", "", backups)
    with store.read_store(archive) as db:
        chunks = {c["area_id"]: c for c in load_chunks(db) if c["source_id"] == "WEB006"}
    assert chunks["cau"]["source_url"] == url and chunks["cau"]["pdf_page"] == 3
    assert chunks["ben_do"]["topic_id"] == "topic-3" and chunks["ben_do"]["item_id"] == "do-du-kich"
    with TestClient(create_app(Settings(_env_file=None, database_url=f"sqlite:///{archive}", embedding_backend="tfidf",
                                        runtime_db_path=tmp_path / "state.db"))) as api:
        hits = api.get("/api/search", params={"q": "Aureolin", "area_id": "ben_do", "topic_id": "topic-3"}).json()["results"]
        assert [(hit["area_id"], hit["source_url"]) for hit in hits] == [("ben_do", url)]
    assert not store.import_files(archive, [path], 900, backups)["batch_id"]
    store.rollback_batch(archive, approval["batch_id"], backups)
    store.rollback_batch(archive, report["batch_id"], backups)
    assert snapshot(archive) == before


def test_chroma_incremental_skips_unchanged_and_metadata_only(tmp_path, monkeypatch):
    import numpy as np

    encoded = []

    class FakeEmbedder:
        def __init__(self, settings):
            pass

        def encode(self, texts, kind):
            encoded.extend(texts)
            return np.array([[1.0, .5] for _ in texts], dtype=np.float32)

    monkeypatch.setattr(vectors, "model_revision", lambda settings: "fake-model")
    monkeypatch.setattr(vectors, "E5Embedder", FakeEmbedder)
    settings = Settings(_env_file=None, vector_db_path=tmp_path / "chroma")
    one, two = {"chunk_id": "one", "content": "first text"}, {"chunk_id": "two", "content": "second text"}
    assert vectors.update_chroma(settings, [one])["upserted"] == 1
    assert vectors.update_chroma(settings, [one, two])["upserted"] == 1
    assert vectors.update_chroma(settings, [one, two])["upserted"] == 0
    updated = vectors.update_chroma(settings, [{**two, "language": "vi"}])
    assert (updated["upserted"], updated["metadata_updated"], updated["removed"]) == (0, 1, 1)
    assert encoded == ["first text", "second text"]
    _, collection = vectors.dense_collection(settings, [{**two, "language": "vi"}])
    assert collection.get()["ids"] == ["two"]


def test_provision_is_taken_from_article_or_paragraph_section_titles():
    from app.services.document_import import provision_of
    assert provision_of("Chapter I · Article 6") == "Article 6"
    assert provision_of("Hồ sơ HB4524 · Chương I, Điều 3 đến 5") == "Điều 3 đến 5"
    assert provision_of("Final Declaration · Paragraph 7") == "Paragraph 7"
    assert provision_of("Vị trí lưu trữ") is None and provision_of(None) is None


def test_chunk_scopes_override_document_and_section_scopes(archive, tmp_path):
    """Sửa metadata: phạm vi theo từng đoạn (chunk_scopes) thắng phạm vi theo mục và theo tài liệu."""
    backups = tmp_path / "backups"
    path = tmp_path / "chunk-scoped.json"
    path.write_text(json.dumps({
        "metadata": {"key": "chunk-scoped-test", "title": "Bài thử nhiều hiện vật", "url": "https://example.invalid/bai-thu",
                     "accessed_at": "2026-12-06", "zone_id": "museum", "topic_id": "topic-4"},
        "sections": [{"title": "Trích đoạn", "text": SAMPLE}],
    }), encoding="utf-8")
    report = store.import_files(archive, [path], 900, backups)
    source = report["files"][0]["source_id"]
    store.set_review(archive, source, store.APPROVED, "Thử nghiệm", "", backups)
    with closing(sqlite3.connect(archive)) as db:
        ids, details = db.execute("select chunk_ids, details from kb_import_documents where source_id=?", (source,)).fetchone()
        first = json.loads(ids)[0]
        details = json.loads(details)
        details["chunk_scopes"] = {first: {"zone_id": "museum", "topic_id": "topic-4", "item_id": "doc-mieu"}}
        db.execute("update kb_import_documents set details=? where source_id=?", (json.dumps(details), source))
        db.commit()
    with store.read_store(archive) as db:
        chunks = {c["chunk_id"]: c for c in load_chunks(db) if c["source_id"] == source}
    assert chunks[first]["item_id"] == "doc-mieu"
    assert all(c.get("item_id") is None and c["topic_id"] == "topic-4" for cid, c in chunks.items() if cid != first)
