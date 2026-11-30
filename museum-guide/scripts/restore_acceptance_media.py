"""Restore the one missing acceptance image by its recorded SHA-256."""
import hashlib
import json
from pathlib import Path
import sys
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.database import import_store as store
from ingest_five_areas import register_images

audit = json.loads((ROOT / "knowledge_base/tai_lieu_5_khu_vuc/verified/source_audit.json").read_text())
entry = next(d for d in audit["documents"] if d.get("doc_key") == "anh-cong-cau-2010")
image = json.loads((ROOT / "knowledge_base/tai_lieu_5_khu_vuc/verified/01.json").read_text())["images"]
path = ROOT / image[0]["image_path"]
path.parent.mkdir(parents=True, exist_ok=True)
if not path.exists():
    with urlopen(Request(entry["download_url"], headers={"User-Agent": "MuseumSourceAudit/1.0"}), timeout=60) as response:
        raw = response.read(8 * 1024 * 1024)
    if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
        raise ValueError("Downloaded image differs from the acceptance checksum")
    path.write_bytes(raw)
if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
    raise ValueError("Image checksum mismatch")
archive = ROOT / "data/imports/project-completion/knowledge/museum-five-zones.db"
print("registered", register_images(archive, image, archive.parent / "backups"), "image")
