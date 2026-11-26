"""Nạp từng khu theo thứ tự và ghi kết quả đối chiếu vào thư mục làm việc."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
import sqlite3
import sys
import uuid
from collections import Counter
from pathlib import Path

from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.config import Settings
from app.database import import_store as store, models as M, repository
from app.knowledge_import import reindex, status
from app.schemas import VisitContext
from app.services.llm_service import LLMService
from app.services.rag_service import RagService
from app.services.retrieval_service import ImageIndex, create_retrieval
from app.services.text_utils import fold
from app.services.visit_context import ContextManager

CATALOG = ROOT / "knowledge_base/tai_lieu_5_khu_vuc/verified"
ZONES = ROOT / "knowledge_base/zones.json"
AREAS = [
    ("cau_hien_luong_song_ben_hai", {"zone_id": "bridge"}),
    ("ky_dai_hien_luong", {"zone_id": "flag"}),
    ("nha_trung_bay", {"zone_id": "museum"}),
    ("ben_do", {"zone_id": "museum", "topic_id": "topic-3"}),
    ("tuong_dai_khat_vong_thong_nhat", {"zone_id": "monument"}),
]
BASE = ROOT / "data/museum.db"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def snapshot(source, destination):
    if not source.is_file():
        raise FileNotFoundError(source)
    with sqlite3.connect(source.as_uri() + "?mode=ro", uri=True) as origin:
        with sqlite3.connect(destination) as target:
            origin.backup(target)


def prepare(stage, directory):
    docs = {}
    files = []
    for number, (area_id, default_scope) in enumerate(AREAS[:stage], 1):
        for doc in read(CATALOG / f"{number:02}.json")["documents"]:
            key = doc["metadata"]["key"]
            if key not in docs:
                docs[key] = {"metadata": {**doc["metadata"], "section_scopes": {}}, "sections": []}
            current = docs[key]
            for section in doc["sections"]:
                title = section["title"]
                scopes = current["metadata"]["section_scopes"]
                if title in scopes:
                    raise ValueError(f"Mục trùng {key}/{title}")
                scopes[title] = {"area_id": area_id, **section.get("scope", default_scope)}
                current["sections"].append({k: v for k, v in section.items() if k != "scope"})
    for key, doc in docs.items():
        path = directory / f"{key}.json"
        write(path, doc)
        files.append(path)
    return files


def load(path, settings):
    with store.read_store(path) as db:
        chunks = repository.load_chunks(db)
        links = repository.chunk_image_links(db)
        events = repository.event_chunk_links(db)
        images = repository.load_images(db)
    return create_retrieval(settings, chunks), ContextManager(ZONES, chunks, links, events), images, links


def register_images(path, entries, backups):
    if not entries:
        return 0
    with store.write_store(path) as db:
        for fields in entries:
            image_path = (ROOT / fields["image_path"]).resolve()
            if not image_path.is_relative_to(ROOT) or hashlib.sha256(image_path.read_bytes()).hexdigest() != fields["sha256"]:
                raise ValueError(f"Không khớp SHA-256 ảnh {fields['image_id']}.")
            stored = db.get(M.Image, fields["image_id"])
            if stored:
                if stored.sha256 != fields["sha256"]:
                    raise ValueError(f"ID ảnh đã được dùng: {stored.image_id}.")
                continue
            source = db.scalar(select(M.Source).where(M.Source.url == fields["source"], M.Source.verification_status == store.APPROVED))
            if source is None:
                raise ValueError(f"Ảnh chưa có nguồn được đối chiếu: {fields['image_id']}.")
            store.backup(path, backups, f"media-{uuid.uuid4().hex}")
            db.add(M.Image(source_id=source.source_id, **fields))
            for chunk in db.scalars(select(M.Chunk).where(M.Chunk.source_id == source.source_id)):
                chunk.image_ids = [*chunk.image_ids, fields["image_id"]]
    return len(entries)


def score_answer(payload, case):
    answer = fold(payload["answer"])
    if not case["ask"]:
        return payload["insufficient_evidence"]
    return (not payload["insufficient_evidence"]
            and all(any(fold(value) in answer for value in alternatives) for alternatives in case["expect"])
            and not any(fold(value) in answer for value in case.get("forbid", [])))


def matches(chunk, case):
    return bool(chunk.get("section") in case["sections"])


async def evaluate(cases, target, baseline, settings, baseline_vector, area_id, scope, sample):
    index, contexts, images, links = load(target, settings)
    bs = Settings(vector_db_path=baseline_vector)
    before, old_contexts, _, _ = load(baseline, bs)
    rag = RagService(settings, index, ImageIndex(images), LLMService(settings),
                     {im["image_id"]: im for im in images}, links)
    jobs = asyncio.Semaphore(2)

    async def run(i, case):
        ids = VisitContext(**case.get("scope", scope))
        language = case.get("lang", "vi")
        visit = contexts.resolve(ids, language)
        previous_visit = old_contexts.resolve(ids, language)
        if visit is None or previous_visit is None:
            raise ValueError(f"Phạm vi câu hỏi không hợp lệ: {ids}")
        q = case["q"]
        hits, trace = index.search(q, k=5, boost_ids=visit.chunk_ids)
        filtered, _ = index.search(q, k=5, flt={"area_id": area_id, "topic_id": ids.topic_id})
        old, old_trace = before.search(q, k=5, boost_ids=previous_visit.chunk_ids)
        expected = next((h.rank for h in hits if h.rank <= 5 and matches(index.chunk(h.chunk_id), case)), None)
        filtered_rank = next((h.rank for h in filtered if h.rank <= 5 and matches(index.chunk(h.chunk_id), case)), None)
        previous = next((h.rank for h in old if before.chunk(h.chunk_id)["source_id"] in case.get("baseline", [])), None)
        result = {"case": i + 1, **case, "mode": trace["mode"], "baseline_mode": old_trace["mode"],
                  "expected_rank": expected, "filtered_expected_rank": filtered_rank,
                  "old_source_rank": previous, "hits": [h.chunk_id for h in hits],
                  "baseline_hits": [before.chunk(h.chunk_id)["source_id"] for h in old]}
        if sample is None or i in sample:
            async with jobs:
                live = await rag.answer(q, language, visit=visit)
            payload = live.payload
            result["answer"] = {k: payload[k] for k in ("answer", "language", "sources", "insufficient_evidence", "mode", "warnings")}
            result["answer_pass"] = score_answer(payload, case)
            result["language_check"] = (payload["language"] == language
                                        and bool(re.search(r"[一-鿿]", payload["answer"])) == (language == "zh"))
            result["citation_pass"] = (any(matches(source, case) and source.get("source_url") and source["cited"] for source in payload["sources"])
                                       if case["ask"] else not payload["sources"] and payload["insufficient_evidence"])
            print(f"  QA {i+1}/{len(cases)} {language} {payload['mode']} {result['answer_pass']}", flush=True)
        return result

    results = await asyncio.gather(*(run(i, case) for i, case in enumerate(cases)))
    positives = [r for r in results if r["ask"]]
    scored = [r for r in results if "answer" in r]
    false_premises = [r for r in scored if r["kind"] == "false_premise"]
    outside = [r for r in scored if not r["ask"]]
    return {"questions": len(results), "answerable": len(positives),
            "expected_hit_at_5": sum(r["expected_rank"] is not None for r in positives),
            "filtered_hit_at_5": sum(r["filtered_expected_rank"] is not None for r in positives),
            "expected_mrr_at_5": round(sum(1/r["expected_rank"] for r in positives if r["expected_rank"]) / len(positives), 3),
            "live_answers": len(scored), "answer_pass": sum(r["answer_pass"] for r in scored),
            "citation_pass": sum(r["citation_pass"] for r in scored),
            "language_check": sum(r["language_check"] for r in scored),
            "false_premise": [sum(r["answer_pass"] for r in false_premises), len(false_premises)],
            "outside": [sum(r["answer_pass"] for r in outside), len(outside)],
            "results": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=int, choices=range(1, 6))
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, default=BASE)
    parser.add_argument("--baseline-vector", type=Path, default=ROOT / "data/chroma")
    parser.add_argument("--sample", action="store_true", help="Sinh trả lời cho tập đại diện đã khai báo; vẫn truy xuất đủ 30 câu.")
    parser.add_argument("--check", action="store_true", help="Chỉ kiểm tra lô đã triển khai, không ghi SQLite.")
    args = parser.parse_args()
    work = args.work.resolve()
    baseline = args.baseline.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out = work / "prepared"
    out.mkdir(exist_ok=True)
    target = work / "museum-five-areas.db"
    pristine = work / "baseline-backup.db"
    stage = args.stage
    report_path = work / f"stage-{stage:02}.json"
    if args.check:
        with store.read_store(target) as db:
            changes, files = store.plan(db, prepare(stage, out), 900, ZONES)
            print(json.dumps({"would_write": len(changes), "files": files}, ensure_ascii=False))
        return
    if report_path.exists():
        print(f"Đã hoàn tất khu {stage}. Xem {report_path}.")
        return
    if stage > 1 and not (work / f"stage-{stage-1:02}.json").is_file():
        parser.error("Cần hoàn thành kiểm thử và báo cáo khu trước.")
    if not pristine.exists():
        snapshot(baseline, pristine)
    if not target.exists():
        snapshot(pristine, target)
    area_id, scope = AREAS[stage-1]
    cohort = read(CATALOG / f"{stage:02}.json")
    if len(cohort["questions"]) < 30:
        parser.error("Mỗi khu cần tối thiểu 30 câu hỏi.")
    inputs = prepare(stage, out)
    with store.read_store(target) as db:
        prev = status(db, None, None, 1)
    batch = store.import_files(target, inputs, 900, work / "backups", ZONES)
    for row in batch["files"]:
        if row["action"] in {"add", "update", "enrich"} or row.get("review_status") == store.PENDING:
            store.set_review(target, row["source_id"], store.APPROVED, "Đối chiếu tư liệu công khai",
                             "Chỉ nạp các mục có thể đối chiếu trong bộ verified. Xem báo cáo 5 khu.", work / "backups")
        elif row["action"] in {"duplicate", "duplicate_url"}:
            raise ValueError(f"Cần xác định nguồn chuẩn cho {row['file']}: {row['source_id']}.")
    verified_images = register_images(target, cohort.get("images", []), work / "backups")
    settings = Settings(database_url="sqlite:///" + str(target), vector_db_path=work / "chroma")
    index = reindex(settings)
    with store.read_store(target) as db:
        after = status(db, None, None, 1)
        counts = Counter(c.get("area_id") for c in repository.load_chunks(db) if c.get("area_id"))
    print(f"Khu {area_id}: +{batch['chunks_added']} đoạn; chỉ mục {index}.", flush=True)
    sample = {n-1 for n in cohort["sample"]} if args.sample else None
    evaluation = asyncio.run(evaluate(cohort["questions"], target, pristine, settings,
                                      args.baseline_vector.resolve(), area_id, scope, sample))
    write(report_path, {"area": area_id, "before": prev, "after": after, "import": batch,
                        "new_chunks_by_area": dict(counts), "verified_images": verified_images,
                        "index": index, "evaluation": evaluation})


if __name__ == "__main__":
    main()
