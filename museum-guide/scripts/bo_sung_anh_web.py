"""Tải ảnh minh hoạ trong knowledge_base/anh_bo_sung_web.json và gắn vào các thẻ hiện vật chưa có ảnh.

Việc script làm (chạy lại nhiều lần vẫn ra cùng kết quả):
  1. Tải ảnh về data/images/web/<ID>.jpg (đổi sang JPEG, cạnh dài tối đa 1600 px).
  2. Ghi một dòng vào bảng images của từng SQLite được chọn (mặc định: data/published/museum-guide.db
     và data/museum.db nếu có), kèm tác giả, nguồn, giấy phép. Sao lưu SQLite trước khi ghi.
  3. Thêm ảnh vào đúng thẻ trong knowledge_base/zones.json.

Chạy từ thư mục museum-guide:
    ../.venv/bin/python scripts/bo_sung_anh_web.py            # tải + nạp
    ../.venv/bin/python scripts/bo_sung_anh_web.py --kiem-tra # chỉ in kế hoạch, không ghi gì
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import shutil
import sqlite3
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.services.text_utils import fold  # noqa: E402

MANIFEST = ROOT / "knowledge_base/anh_bo_sung_web.json"
ZONES = ROOT / "knowledge_base/zones.json"
IMAGE_DIR = Path("data/images/web")
DEFAULT_DBS = [ROOT / "data/published/museum-guide.db", ROOT / "data/museum.db"]
USER_AGENT = "HienLuongMuseumGuide/1.0 (student project; image attribution kept)"
MAX_SIDE = 1600
MAX_BYTES = 20 * 1024 * 1024


def download(entry: dict) -> bytes:
    headers = {"User-Agent": USER_AGENT, "Accept": "image/avif,image/webp,image/png,image/jpeg,*/*"}
    if entry.get("referer"):
        headers["Referer"] = entry["referer"]
    last: Exception | None = None
    for attempt in range(3):
        try:
            with urlopen(Request(entry["download_url"], headers=headers), timeout=60) as response:
                raw = response.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError("ảnh quá lớn")
            return raw
        except Exception as exc:  # mạng chập chờn: thử lại
            last = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Không tải được {entry['image_id']} từ {entry['download_url']}: {last}")


def to_jpeg(raw: bytes) -> tuple[bytes, int, int]:
    from PIL import Image

    with Image.open(io.BytesIO(raw)) as im:
        im.load()
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, (255, 255, 255))
            bg.paste(im, mask=im.getchannel("A"))
            im = bg
        else:
            im = im.convert("RGB")
        im.thumbnail((MAX_SIDE, MAX_SIDE))
        out = io.BytesIO()
        im.save(out, "JPEG", quality=88, optimize=True)
        return out.getvalue(), im.width, im.height


def credit(entry: dict) -> str:
    parts = [f"Tác giả: {entry['author']}" if entry.get("author") else None,
             f"Nguồn: {entry['publisher']}",
             f"Giấy phép {entry['license']}" if entry.get("license") else "Ảnh báo chí, bản quyền thuộc tờ báo; chỉ dùng cho học tập"]
    return ". ".join(p for p in parts if p)


def row_for(entry: dict, rel_path: str, sha: str, width: int, height: int) -> dict:
    t = entry["title"]
    in_museum = bool(entry.get("in_museum"))  # ảnh báo chí chụp ngay trong Nhà trưng bày, không phải ảnh minh hoạ
    lead = "Ảnh chụp tại Nhà trưng bày Vĩ tuyến 17." if in_museum else "Ảnh tư liệu, không phải hiện vật của nhà trưng bày." if entry.get("archival") else "Ảnh minh hoạ, không phải hiện vật của nhà trưng bày."
    caption = f"{lead} {credit(entry)}. {entry['page_url']}"
    keywords = entry.get("keywords", [])
    return {
        "image_id": entry["image_id"], "kind": "contemporary_photo" if entry.get("modern") else "archive_photo",
        "source_id": None, "filename_title": None, "metadata_basis": json.dumps({"manifest": MANIFEST.name}),
        "filename": Path(rel_path).name, "image_path": rel_path,
        "title": t["vi"], "title_en": t["en"], "title_zh": t["zh"],
        "visual_description": entry["visual_description"], "historical_context": entry["context"],
        "location": entry["location"], "location_confidence": "medium",
        "time_period": entry.get("date") or ("Ảnh chụp thời nay" if entry.get("modern") else "Chưa xác định"),
        "estimated_date": entry.get("date") or "Chưa xác định", "main_objects": json.dumps(keywords, ensure_ascii=False),
        "visible_text": json.dumps([], ensure_ascii=False),
        "people_description": "Tên người theo chú thích của nguồn ảnh, không tự nhận dạng." if entry.get("archival") else "Không xác định danh tính.",
        "historical_significance": ("Ảnh chụp nội dung đang trưng bày; xem nguồn kèm theo." if in_museum
                                    else "Ảnh minh hoạ cho thẻ hiện vật chưa có ảnh; xem nguồn kèm theo."),
        "related_events": "[]", "related_book_topics": "[]", "related_book_pages": "[]",
        "keywords": json.dumps(keywords, ensure_ascii=False),
        "source": f"{entry['publisher']}; {entry['page_url']}" + (f"; tác giả {entry['author']}" if entry.get("author") else ""),
        "watermarks": json.dumps(entry.get("watermarks", []), ensure_ascii=False),
        "rights_status": entry.get("license") or "Bản quyền của báo, dùng cho học tập, có ghi nguồn",
        "confidence_level": "medium",
        "verification_notes": (f"Ảnh tìm trên Internet ngày {entry.get('found', '18-12-2026')}; nội dung ảnh đã được xem lại, chú thích dựa trên trang nguồn."),
        "duplicate_group": None, "similar_scene_group": None, "sha256": sha, "phash": None,
        "width": width, "height": height, "file_format": "JPEG", "pdf_page": None, "printed_page": None, "bbox": None,
        "caption": caption, "caption_status": "web_museum_photo" if in_museum else "web_illustration", "in_gallery": 0,
        "search_text": fold(" ".join([t["vi"], t["en"], t["zh"], entry["visual_description"], entry["context"], " ".join(keywords)])),
    }


def upsert(db: Path, rows: list[dict]) -> int:
    con = sqlite3.connect(db)
    try:
        columns = [r[1] for r in con.execute("PRAGMA table_info(images)")]
        if not columns:
            raise RuntimeError(f"{db} không có bảng images")
        backup = db.with_name(f"{db.stem}.truoc-anh-web.bak")
        if not backup.exists():
            shutil.copy2(db, backup)
        with con:
            for row in rows:
                values = {k: v for k, v in row.items() if k in columns}
                cols = ", ".join(values)
                marks = ", ".join("?" for _ in values)
                con.execute(f"INSERT OR REPLACE INTO images ({cols}) VALUES ({marks})", list(values.values()))
        return con.execute("SELECT COUNT(*) FROM images").fetchone()[0]
    finally:
        con.close()


def link_sections(db: Path, manifest: list[dict]) -> int:
    """Nối ảnh với đoạn tư liệu có tiêu đề mục nêu trong `sections`, để câu trả lời dẫn đoạn đó hiện kèm ảnh."""
    con, n = sqlite3.connect(db), 0
    try:
        with con:
            for entry in manifest:
                if not entry.get("sections"):
                    continue
                con.execute("DELETE FROM relations WHERE from_type='image' AND from_id=? AND to_type='chunk'", (entry["image_id"],))
                for section in entry["sections"]:
                    for (cid,) in con.execute("SELECT chunk_id FROM chunks WHERE section=? AND verification_status='reviewed_verified'", (section,)).fetchall():
                        con.execute("INSERT INTO relations (from_type, from_id, to_type, to_id, relation, basis, confidence) "
                                    "VALUES ('image', ?, 'chunk', ?, 'topic_corroborated_by_document', ?, 'medium')",
                                    (entry["image_id"], cid, "chú thích của nguồn ảnh cùng nội dung với đoạn tư liệu"))
                        n += 1
        return n
    finally:
        con.close()


def refresh_sidecar(db: Path, n_images: int) -> None:
    """data/published/museum-guide.json ghi số lượng và SHA-256 của SQLite đã phát hành."""
    sidecar = db.with_suffix(".json")
    if not sidecar.is_file():
        return
    meta = json.loads(sidecar.read_text(encoding="utf-8"))
    meta.setdefault("counts", {})["images"] = n_images
    meta["sha256"] = hashlib.sha256(db.read_bytes()).hexdigest()
    sidecar.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def find_item(zones: dict, target: str) -> dict:
    museum = zones["museum"]
    group, item_id = target.split("/", 1)
    items = museum["hall"]["items"] if group == "hall" else next(t for t in museum["topics"]["topics"] if t["id"] == group)["items"]
    return next(it for it in items if it["id"] == item_id)


def zone_entry(entry: dict, row: dict) -> dict:
    iid = entry["image_id"]
    return {"image_id": iid, "title": row["title"], "title_en": row["title_en"], "title_zh": row["title_zh"],
            "caption": row["caption"], "kind": row["kind"], "time_period": row["time_period"],
            "image_url": f"/api/images/{iid}/file", "medium_url": f"/api/images/{iid}/file?size=medium",
            "thumb_url": f"/api/images/{iid}/file?size=thumb"}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", action="append", type=Path, help="SQLite cần nạp (lặp lại được). Mặc định: bản phát hành và data/museum.db")
    ap.add_argument("--kiem-tra", action="store_true", help="chỉ in kế hoạch, không tải và không ghi")
    ap.add_argument("--chi", nargs="+", metavar="ID", help="chỉ xử lý các ảnh này (vd. WIMG22 WIMG23)")
    args = ap.parse_args(argv)

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))["images"]
    if args.chi:
        manifest = [entry for entry in manifest if entry["image_id"] in set(args.chi)]
    zones = json.loads(ZONES.read_text(encoding="utf-8"))
    dbs = [p.resolve() for p in (args.db or [p for p in DEFAULT_DBS if p.is_file()])]
    for entry in manifest:
        for target in entry["targets"]:
            find_item(zones, target)  # báo lỗi sớm nếu thẻ không tồn tại
    if args.kiem_tra:
        for entry in manifest:
            print(f"{entry['image_id']}: {entry['title']['vi']} → {', '.join(entry['targets'])} ({entry['publisher']})")
        print("SQLite:", ", ".join(map(str, dbs)) or "(không có)")
        return 0

    (ROOT / IMAGE_DIR).mkdir(parents=True, exist_ok=True)
    rows = []
    for entry in manifest:
        rel = str(IMAGE_DIR / f"{entry['image_id']}.jpg")
        path = ROOT / rel
        if path.is_file():
            data = path.read_bytes()
            from PIL import Image
            with Image.open(path) as im:
                width, height = im.size
            state = "đã có"
        else:
            if entry.get("local"):
                raise SystemExit(f"Thiếu {rel}: ảnh do nhóm cung cấp, không tải tự động")
            data, width, height = to_jpeg(download(entry))
            path.write_bytes(data)
            state = "đã tải"
        rows.append(row_for(entry, rel, hashlib.sha256(data).hexdigest(), width, height))
        print(f"{entry['image_id']} {state}: {rel} ({width}×{height})")

    for db in dbs:
        n = upsert(db, rows)
        print(f"Nối ảnh với {link_sections(db, manifest)} đoạn tư liệu trong {db.name}")
        if db.parent.name == "published":
            refresh_sidecar(db, n)
        print(f"Nạp {len(rows)} ảnh vào {db} (tổng {n} ảnh)")

    for entry, row in zip(manifest, rows):
        for target in entry["targets"]:
            item = find_item(zones, target)
            item["images"] = [im for im in item.get("images", []) if im.get("image_id") != entry["image_id"]]
            item["images"].append(zone_entry(entry, row))
    ZONES.write_text(json.dumps(zones, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Đã gắn ảnh vào {sum(len(e['targets']) for e in manifest)} thẻ trong {ZONES.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
