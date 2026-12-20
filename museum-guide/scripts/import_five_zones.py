"""Add the reviewed five-zone sections to a separate copy of the existing archive."""
from __future__ import annotations

import argparse
from pathlib import Path
from shutil import copytree

from ingest_five_areas import AREAS, CATALOG, ZONES, load, prepare, read, snapshot, write
from app.config import Settings
from app.database import import_store as store
from app.knowledge_import import reindex


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--baseline-vector", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    work = args.work.resolve()
    prepared = work / "prepared"
    prepared.mkdir(parents=True, exist_ok=True)
    target = work / "museum-five-zones.db"
    vector = work / "chroma"
    if args.baseline.resolve() == target or args.baseline_vector.resolve() == vector:
        parser.error("Dùng DB và Chroma đích khác với nguồn.")
    if not target.exists():
        snapshot(args.baseline.resolve(), target)
    if not vector.exists():
        copytree(args.baseline_vector, vector)
    cohorts = read(CATALOG / "five_zones_additions.json")
    documents = {p.stem: read(p) for p in prepare(5, prepared)}
    areas = {scope["zone_id"]: area for area, scope in AREAS if "topic_id" not in scope}
    areas["union"] = "nha_lien_hop"
    areas["donbienphong"] = "don_cong_an_hien_luong"
    # Xác thực bản cộng dồn đã khớp ID đang dùng trước khi cập nhật từng khu.
    for zone, additions in cohorts.items():
        paths = []
        for key, addition in additions.items():
            if key not in documents:
                documents[key] = {"metadata": {**addition["metadata"], "section_scopes": {}}, "sections": []}
            document = documents[key]
            scopes = document["metadata"]["section_scopes"]
            for section in addition["sections"]:
                if section["title"] in scopes:
                    raise ValueError(f"Mục trùng {key}/{section['title']}")
                scopes[section["title"]] = {"area_id": areas[zone], "zone_id": zone, **{
                    k: section[k] for k in ("topic_id", "item_id") if k in section}}
                document["sections"].append({k: v for k, v in section.items() if k not in {"topic_id", "item_id"}})
            paths.append(prepared / f"{key}.json")
        # Lần chạy lại trên kết quả hoàn chỉnh phải đối chiếu toàn bộ gói nguồn.
        if (work / "index.json").exists() and zone != tuple(cohorts)[-1]:
            continue
        if (work / "index.json").exists():
            paths = [prepared / f"{key}.json" for key in dict.fromkeys(
                key for additions in cohorts.values() for key in additions)]
        for path in paths:
            write(path, documents[path.stem])
        if not paths:
            continue
        with store.read_store(target) as db:
            planned, listing = store.plan(db, paths, 900, ZONES)
            current = {d.source_id: set(d.chunk_ids) for d in store.registry(db)}
        for doc in planned:
            if current.get(doc.source_id, set()) - store.chunk_rows(doc, doc.source_id).keys():
                raise ValueError(f"Bản mới thay hoặc bỏ đoạn đang dùng của {doc.source_id}.")
        if any(row["action"] in {"duplicate", "duplicate_url"} for row in listing):
            raise ValueError(f"Trùng nguồn, cần xem lại {listing}")
        report = store.import_files(target, paths, 900, work / "backups", ZONES)
        for row in report["files"]:
            if row["action"] != "unchanged" or row["review_status"] == store.PENDING:
                store.set_review(target, row["source_id"], store.APPROVED, "Đối chiếu bộ năm khu",
                                 "Các mục đã so với tài liệu gốc hoặc hồ sơ đã duyệt. Xem museum-guide/docs/RAG_EVALUATION_REPORT.md.",
                                 work / "backups")
        write(work / f"import-{zone}.json", report)
        print(zone, report["chunks_added"], flush=True)
    # A fresh handoff contains the 683-record archive, not the intermediate
    # five-area database used during development. Import untouched base documents
    # too; otherwise recovery silently produces 723 rather than 746 records.
    all_paths = []
    for key, document in documents.items():
        path = prepared / f"{key}.json"
        write(path, document)
        all_paths.append(path)
    complete = store.import_files(target, all_paths, 900, work / "backups", ZONES)
    for row in complete["files"]:
        if row["action"] != "unchanged" or row["review_status"] == store.PENDING:
            store.set_review(target, row["source_id"], store.APPROVED, "Khôi phục hồ sơ verified trong gói bàn giao",
                             "Khôi phục trạng thái theo verified/01–05.json và five_zones_additions.json; không duyệt nguồn mới.",
                             work / "backups")
    write(work / "import-complete.json", complete)
    settings = Settings(database_url=f"sqlite:///{target}", vector_db_path=vector)
    result = reindex(settings)
    index, scopes, _, _ = load(target, settings)
    if index.dense is None:
        raise RuntimeError("Không mở được Chroma sau đồng bộ.")
    for zone in cohorts:
        if not scopes.has_scope(zone, None, None):
            raise RuntimeError(f"Thiếu phạm vi {zone}.")
    write(work / "index.json", result)
    print(result, flush=True)


if __name__ == "__main__":
    main()
