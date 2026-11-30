"""Capture referenced originals without changing curated claims or review status."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


class SourceText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hidden = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "noscript"}:
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style", "noscript"}:
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, value):
        if not self.hidden and value.strip():
            self.parts.append(value.strip())


def extract_capture(folder, record):
    """Keep whole-source text for inspection, separate from curated KB excerpts."""
    if record["status"] != "captured":
        return
    path = folder / record["file"]
    raw = path.read_bytes()
    target = path.with_suffix(".extracted.txt")
    if raw.startswith(b"%PDF"):
        proc = subprocess.run(["pdftotext", "-layout", str(path), str(target)], capture_output=True)
        record["text_extracted"] = proc.returncode == 0
    elif raw.startswith(b"\xd0\xcf\x11\xe0"):
        proc = subprocess.run(["textutil", "-convert", "txt", "-stdout", "-format", "doc", str(path)], capture_output=True)
        if proc.returncode == 0:
            target.write_bytes(proc.stdout)
        record["text_extracted"] = proc.returncode == 0
    elif raw.startswith((b"\xff\xd8", b"\x89PNG")):
        record["text_extracted"] = False
        record["extraction_note"] = "Image binary; see image catalogue and visual review."
    else:
        parser = SourceText()
        parser.feed(raw.decode("utf-8", errors="replace"))
        target.write_text("\n".join(parser.parts))
        record["text_extracted"] = True
    if record.get("text_extracted"):
        record["extracted_file"] = target.name
        record["extracted_characters"] = len(target.read_text(errors="replace"))
        record["extraction_note"] = "Whole-source extraction; may include navigation or OCR errors. Not auto-approved historical evidence."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    audit = json.loads((ROOT / "knowledge_base/tai_lieu_5_khu_vuc/verified/source_audit.json").read_text())
    urls = {d["url"] for d in audit["documents"] if d.get("doc_key")}
    for source in json.loads((ROOT / "knowledge_base/sources.json").read_text()):
        if (source.get("url") or "").startswith("http"):
            urls.add(source["url"])
    for path in (ROOT / "research_sources/shared/prepared").glob("*.json"):
        url = json.loads(path.read_text()).get("metadata", {}).get("url")
        if url:
            urls.add(url)
    catalog = ROOT.parent / "tai_lieu_bo_sung/03_DANH_MUC_LINK_TAI_LIEU.md"
    if catalog.exists():
        urls.update(re.findall(r"<(https?://[^>]+)>", catalog.read_text()))
    manifest = args.output / "manifest.json"
    previous = {r["url"]: r for r in json.loads(manifest.read_text())} if manifest.exists() else {}

    def fetch(url):
        old = previous.get(url)
        if old and old["status"] == "captured" and (args.output / old["file"]).is_file():
            return old
        key = hashlib.sha256(url.encode()).hexdigest()[:20]
        record = {"url": url, "captured_at": datetime.now(timezone.utc).isoformat()}
        if url.endswith("_panoramio_(1"):
            return {**record, "status": "unavailable", "error": "Malformed truncated URL in supplied catalogue; complete Commons URL is audited separately."}
        try:
            with urlopen(Request(url, headers={"User-Agent": "MuseumSourceAudit/1.0"}), timeout=30) as response:
                raw = response.read(64 * 1024 * 1024 + 1)
                if len(raw) > 64 * 1024 * 1024:
                    raise ValueError("source exceeds 64 MiB")
                extension = ".pdf" if raw.startswith(b"%PDF") else ".html"
                target = args.output / (key + extension)
                target.write_bytes(raw)
                record.update(status="captured", resolved_url=response.url, file=target.name,
                              sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw))
                if extension == ".pdf":
                    result = subprocess.run(["pdftotext", "-layout", str(target), str(target.with_suffix(".txt"))],
                                            capture_output=True, text=True)
                    record["text_extracted"] = result.returncode == 0
        except Exception as exc:
            record.update(status="unavailable", error=f"{type(exc).__name__}: {exc}")
        print(record["status"], url, flush=True)
        return record

    with ThreadPoolExecutor(max_workers=5) as pool:
        rows = list(pool.map(fetch, sorted(urls)))
    for record in rows:
        extract_capture(args.output, record)
    (args.output / "manifest.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
