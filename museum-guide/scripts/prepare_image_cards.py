"""Create separately labelled, searchable image descriptions in a candidate archive.

The acceptance archive is never modified. Visual observations are not promoted
to verified historical identities or dates; captions retain their original basis.
"""
import argparse
import json
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from sqlalchemy import select
from app.database import import_store as store, models as M
from app.services.text_utils import fold


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    args.output = args.output.resolve()
    if args.output.resolve() == args.archive.resolve():
        p.error("Use a separate candidate database.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if not args.output.exists():
        with sqlite3.connect(f"file:{args.archive.resolve()}?mode=ro", uri=True) as source, sqlite3.connect(args.output) as target:
            source.backup(target)
    cards = []
    observations = json.loads((ROOT / "knowledge_base/image_visual_review.json").read_text())["observations"]
    with store.write_store(args.output) as db:
        for im in db.scalars(select(M.Image)):
            source_id = im.source_id or "SRC001"
            if db.get(M.Source, source_id) is None:
                raise ValueError(f"Missing provenance for {im.image_id}")
            basis = im.metadata_basis or {}
            parts = [f"Ảnh {im.image_id}: {im.title}.",
                     f"Quan sát trực tiếp: {observations.get(im.image_id, im.visual_description)}"]
            if im.caption:
                parts.append(f"Chú thích nguồn ({im.caption_status or 'chưa xác minh'}): {im.caption}")
            # Uncertain identity/date claims must remain attributed metadata.
            parts.append(f"Thời kỳ ghi trong metadata: {im.time_period}. Căn cứ tiêu đề: {basis.get('title', 'metadata chưa xác minh')}.")
            parts.append("Không suy ra tên người, ngày chụp, bờ sông hoặc kích thước công trình chỉ từ ảnh. Ảnh hiện đại không chứng minh hiện trạng lịch sử.")
            text = "\n".join(parts)
            cid = f"IMAGE-CARD-{im.image_id}"
            source = db.get(M.Source, source_id)
            db.merge(M.Chunk(chunk_id=cid, source_id=source_id, source_title=source.title,
                source_type="CONTEMPORARY_PHOTO" if im.kind == "contemporary_photo" else "ARCHIVAL_PHOTO",
                language="vi", title=im.title, category="image_description",
                section=f"Hồ sơ ảnh {im.image_id}", content=text, folded=fold(text),
                pdf_page=im.pdf_page, printed_page=im.printed_page, image_ids=[im.image_id],
                keywords=im.keywords, confidence="low", verification_status="visual_metadata_attributed",
                needs_review=True, config_id="image-card-v1"))
            cards.append({"image_id": im.image_id, "chunk_id": cid, "source_id": source_id,
                          "caption_status": im.caption_status, "metadata_basis": basis})
    args.output.with_suffix(".image-cards.json").write_text(json.dumps(cards, ensure_ascii=False, indent=2))
    print(json.dumps({"image_cards": len(cards), "database": str(args.output)}))


if __name__ == "__main__":
    main()
