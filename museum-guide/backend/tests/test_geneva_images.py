"""Hỏi về Hiệp định Genève hoặc Hội nghị Trung Giã thì kho có ảnh nối đúng đoạn tư liệu, file ảnh có thật."""
import json
import sqlite3
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
pytestmark = pytest.mark.integration


@pytest.mark.parametrize("section,image", [("Ai ký Hiệp định Genève về Việt Nam", "WIMG22"), ("Hiệp định Genève được ký ở đâu", "WIMG22"),
                                           ("Tuyên bố cuối cùng của Hội nghị Genève", "WIMG24"),
                                           ("Hội nghị Trung Giã họp ở đâu, khi nào", "WIMG30")])
def test_passage_has_its_photograph(section, image):
    db = sqlite3.connect(f"file:{ROOT / 'data/published/museum-guide.db'}?mode=ro", uri=True)
    linked = {r[0] for r in db.execute(
        "select r.from_id from relations r join chunks c on c.chunk_id=r.to_id where r.from_type='image' and r.to_type='chunk' "
        "and c.section=? and c.verification_status='reviewed_verified'", (section,))}
    assert image in linked
    path, rights = db.execute("select image_path, rights_status from images where image_id=?", (image,)).fetchone()
    assert (ROOT / path).is_file() and rights


def test_local_photos_are_credited():
    images = json.loads((ROOT / "knowledge_base/anh_bo_sung_web.json").read_text(encoding="utf-8"))["images"]
    for entry in (x for x in images if x.get("local")):
        assert entry["page_url"].startswith("https://") and entry["publisher"] and (ROOT / f"data/images/web/{entry['image_id']}.jpg").is_file()
