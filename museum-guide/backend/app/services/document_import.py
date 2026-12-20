"""Đọc tài liệu cục bộ và chia đoạn, giữ vị trí gốc để trích dẫn."""
from __future__ import annotations

import hashlib
import io
import json
import re
import unicodedata
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from textwrap import wrap
from xml.etree import ElementTree as ET

from pydantic import BaseModel, ConfigDict, Field

from .text_utils import detect_language, fold, split_sentences

FORMATS = {".pdf", ".docx", ".txt", ".md", ".markdown", ".json"}
MAX_FILE_BYTES = 64 * 1024 * 1024
FORMAT_VERSION = 1
SOURCE_TYPES = {"IMPORTED_DOCUMENT", "BOOK", "HISTORICAL_DOCUMENT", "ACADEMIC_RESEARCH",
                "MUSEUM_DESCRIPTION", "REFERENCE_WORK", "SECONDARY_ARTICLE", "WEB_ARTICLE",
                "CURATOR_NOTE"}
HEADING = re.compile(r"^\s*(?:(#{1,6})\s+(.+?)\s*#*|((?:Chương|Phần|Mục|Điều|Chapter|Section)\s+[\wIVX]+(?:[.\s:]|$).{0,140}))\s*$", re.I)
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def checksum(value) -> str:
    return digest(json.dumps(value, ensure_ascii=False, sort_keys=True).encode())


class SectionScope(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    area_id: str = Field(pattern=r"^[\w-]{1,64}$")
    zone_id: str = Field(pattern=r"^[\w-]{1,64}$")
    topic_id: str | None = Field(default=None, pattern=r"^[\w-]{1,64}$")
    item_id: str | None = Field(default=None, pattern=r"^[\w-]{1,64}$")


class Metadata(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    key: str | None = Field(default=None, max_length=512)
    title: str | None = Field(default=None, max_length=500)
    author: str | None = Field(default=None, max_length=500)
    publisher: str | None = Field(default=None, max_length=500)
    origin: str | None = Field(default=None, max_length=1000)
    url: str | None = Field(default=None, pattern=r"^https?://[^\s]+$", max_length=2000)
    language: str | None = Field(default=None, pattern=r"^(vi|en|zh)$")
    source_type: str = "IMPORTED_DOCUMENT"
    classification: str = Field(default="reference", pattern=r"^(primary|secondary|research|reference)$")
    document_date: str | None = Field(default=None, max_length=32)
    zone_id: str | None = Field(default=None, pattern=r"^[\w-]{1,64}$")
    topic_id: str | None = Field(default=None, pattern=r"^[\w-]{1,64}$")
    item_id: str | None = Field(default=None, pattern=r"^[\w-]{1,64}$")
    first_printed_page: int | None = Field(default=None, ge=1)
    accessed_at: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    existing_source_id: str | None = Field(default=None, pattern=r"^[\w-]{1,32}$")
    section_scopes: dict[str, SectionScope] = Field(default_factory=dict)


@dataclass(frozen=True)
class Part:
    text: str
    section: str | None = None
    pdf_page: int | None = None
    printed_page: int | None = None


class JsonSection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, max_length=500)
    text: str
    printed_page: int | None = Field(default=None, ge=1)
    pdf_page: int | None = Field(default=None, ge=1)


class JsonDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")
    metadata: dict = Field(default_factory=dict)
    text: str | None = None
    sections: list[JsonSection] | None = None


@dataclass
class Parsed:
    path: Path
    metadata: Metadata
    identity: str
    file_hash: str
    input_hash: str
    content_hash: str
    revision: str
    chunks: list[Part]
    pages: list[dict]

    @property
    def source_id(self) -> str:
        return self.metadata.existing_source_id or f"IMP-{self.identity[:28]}"

    def summary(self) -> dict:
        return {"file": self.path.name, "source_id": self.source_id, "title": self.metadata.title,
                "language": self.metadata.language, "chunks": len(self.chunks), "pdf_pages": self.pages,
                "content_hash": self.content_hash}


def input_bytes(path: Path, limit: int = MAX_FILE_BYTES) -> bytes:
    with path.open("rb") as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"{path.name}: vượt giới hạn {limit} byte.")
    return data


def read_input(path: Path, max_chars: int) -> tuple[bytes, dict, str, str]:
    if path.suffix.lower() not in FORMATS:
        raise ValueError(f"{path.name}: định dạng không được hỗ trợ.")
    raw = input_bytes(path)
    sidecar = path.with_name(path.name + ".meta.json")
    metadata = json.loads(input_bytes(sidecar, 256_000)) if sidecar.is_file() else {}
    if not isinstance(metadata, dict):
        raise ValueError(f"{sidecar.name}: metadata phải là đối tượng JSON.")
    byte_hash = digest(raw)
    return raw, metadata, byte_hash, checksum([FORMAT_VERSION, path.suffix.lower(), byte_hash, metadata, max_chars])


def normalize(value: str) -> str:
    return unicodedata.normalize("NFC", value).replace("\r\n", "\n").replace("\r", "\n").strip()


class Sections:
    def __init__(self):
        self.headings: dict[int, str] = {}
        self.parts: list[Part] = []

    def heading(self, level: int, label: str) -> None:
        self.headings = {i: s for i, s in self.headings.items() if i < level}
        if label.strip():
            self.headings[level] = label.strip()[:500]

    def add(self, text: str, pdf_page=None, printed_page=None) -> None:
        text = " ".join(normalize(text).split())
        if any(c.isalnum() for c in text):
            self.parts.append(Part(text, " / ".join(self.headings.values()) or None, pdf_page, printed_page))

    def lines(self, text: str, pdf_page=None, printed_page=None) -> None:
        # TXT/Markdown dùng đoạn ngăn bằng dòng trống; tiêu đề ngắt đoạn ngay lập tức.
        buf: list[str] = []
        fence = False
        for line in [*normalize(text).split("\n"), ""]:
            if re.match(r"^\s*(?:`{3,}|~{3,})", line):
                fence = not fence
                continue
            heading = None if fence else HEADING.fullmatch(line)
            if not line.strip() or heading:
                self.add(" ".join(buf), pdf_page, printed_page)
                buf.clear()
                if heading:
                    self.heading(len(heading[1] or "#"), heading[2] or heading[3])
            else:
                buf.append(line)


def _good_text_layer(text: str, min_letters: int) -> bool:
    visible = [c for c in text if not c.isspace()]
    bad = sum(c == "\ufffd" or unicodedata.category(c).startswith("C") for c in visible)
    return bool(visible) and bad / len(visible) < .03 and sum(c.isalpha() for c in visible) >= max(min_letters, len(visible) * .3)


def _ocr_page(page, language: str) -> str:
    import pymupdf
    import pytesseract
    from PIL import Image

    # Render giới hạn pixel cho bản scan khổ lớn.
    scale = min(300 / 72, 4500 / max(page.rect.width, page.rect.height))
    pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), colorspace=pymupdf.csGRAY, alpha=False)
    image = Image.frombytes("L", (pix.width, pix.height), pix.samples)
    try:
        return pytesseract.image_to_string(image, lang=language, config="--psm 3", timeout=90)
    except (pytesseract.TesseractError, pytesseract.TesseractNotFoundError) as exc:
        raise ValueError(f"OCR cần Tesseract và gói ngôn ngữ {language}. Xem museum-guide/README.md (mục Nạp và duyệt tư liệu vào kho). {exc}") from exc


def _pdf(raw: bytes, sections: Sections, metadata: dict, pages: list[dict]) -> dict:
    import pymupdf

    languages = {"vi": "vie", "en": "eng", "zh": "chi_sim"}
    ocr_language = languages.get(metadata.get("language"), "vie")
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        if doc.needs_pass:
            raise ValueError("PDF được mã hóa. Cần bản tài liệu mở được.")
        outline: dict[int, list[tuple[int, str]]] = {}
        for level, label, page_number in doc.get_toc():
            outline.setdefault(page_number, []).append((level, label))
        for number, page in enumerate(doc, 1):
            direct = page.get_text(sort=True)
            if _good_text_layer(direct, 40):
                text, method = direct, "text_layer"
            else:
                images = page.get_image_info()
                scan = any((pymupdf.Rect(im["bbox"]) & page.rect).get_area() > .55 * page.rect.get_area() for im in images)
                if _good_text_layer(direct, 1) and not scan:
                    text, method = direct, "text_layer_short"
                elif not direct.strip() and not images and not page.get_drawings():
                    text, method = "", "blank"
                else:
                    text, method = _ocr_page(page, ocr_language), "ocr"
            for level, label in outline.get(number, []):
                sections.heading(level, label)
            first_printed = metadata.get("first_printed_page")
            printed = first_printed + number - 1 if first_printed is not None else None
            start = len(sections.parts)
            sections.lines(text, number, printed)
            pages.append({"pdf_page": number, "printed_page": printed, "method": method,
                          "text_chars": len(text.strip()), "has_content": len(sections.parts) > start})
        attrs = doc.metadata or {}
        return {k: attrs.get(k) for k in ("title", "author") if attrs.get(k)}


def _docx(raw: bytes, sections: Sections) -> dict:
    def xml(doc, name):
        if name not in doc.namelist():
            return None
        with doc.open(name) as f:
            data = f.read(16 * 1024 * 1024 + 1)
        if len(data) > 16 * 1024 * 1024 or b"<!DOCTYPE" in data.upper():
            raise ValueError(f"DOCX: XML không được hỗ trợ: {name}")
        return ET.fromstring(data)

    with zipfile.ZipFile(io.BytesIO(raw)) as doc:
        main = xml(doc, "word/document.xml")
        styles = xml(doc, "word/styles.xml")
        core = xml(doc, "docProps/core.xml")
    if main is None or (body := main.find(W + "body")) is None:
        raise ValueError("DOCX thiếu phần văn bản.")
    levels = {}
    if styles is not None:
        for style in styles.findall(W + "style"):
            level = style.find(f"{W}pPr/{W}outlineLvl")
            if level is not None:
                levels[style.get(W + "styleId")] = int(level.get(W + "val")) + 1

    def text(p):
        return "".join(n.text or "" if n.tag == W + "t" else " " for n in p.iter()
                       if n.tag in {W + "t", W + "tab", W + "br"})

    for node in body:
        if node.tag == W + "p":
            value = text(node)
            style = node.find(f"{W}pPr/{W}pStyle")
            style_id = style.get(W + "val", "") if style is not None else ""
            heading = re.fullmatch(r"Heading([1-9])", style_id, re.I)
            level = node.find(f"{W}pPr/{W}outlineLvl")
            if level is not None:
                sections.heading(int(level.get(W + "val")) + 1, value)
            elif heading or style_id in levels:
                sections.heading(int(heading[1]) if heading else levels[style_id], value)
            else:
                sections.add(value)
        elif node.tag == W + "tbl":
            for row in node.findall(W + "tr"):
                sections.add(" | ".join(" ".join(text(p) for p in cell.iter(W + "p")) for cell in row.findall(W + "tc")))
    dc = "{http://purl.org/dc/elements/1.1/}"
    return {key: core.findtext(dc + tag) for key, tag in
            (("title", "title"), ("author", "creator"), ("publisher", "publisher"))} if core is not None else {}


def chunks_for(parts: list[Part], max_chars: int) -> list[Part]:
    seen: set[Part] = set()
    out: list[Part] = []
    buf = ""
    locator: tuple = (None, None, None)

    def flush():
        chunk = Part(buf, *locator)
        if buf and chunk not in seen:
            out.append(chunk)
            seen.add(chunk)

    for part in parts:
        position = (part.section, part.pdf_page, part.printed_page)
        if position != locator:
            flush()
            buf, locator = "", position
        units = [part.text] if len(part.text) <= max_chars else split_sentences(part.text)
        for unit in units:
            for piece in wrap(unit, max_chars):
                if buf and len(buf) + 1 + len(piece) > max_chars:
                    flush()
                    buf = ""
                buf = f"{buf}\n{piece}" if buf else piece
    flush()
    return out


def parse(path: Path, data: tuple[bytes, dict, str, str], max_chars: int) -> Parsed:
    raw, overrides, file_hash, input_hash = data
    ext = path.suffix.lower()
    sections = Sections()
    pages: list[dict] = []
    embedded: dict = {}
    if ext == ".json":
        document = JsonDocument.model_validate_json(raw)
        embedded = document.metadata
        if (document.text is None) == (document.sections is None):
            raise ValueError("JSON cần đúng một trong hai trường text hoặc sections.")
        if document.sections is not None:
            for part in document.sections:
                sections.headings.clear()
                sections.heading(1, part.title or "")
                sections.lines(part.text, pdf_page=part.pdf_page, printed_page=part.printed_page)
        else:
            sections.lines(document.text or "")
    elif ext == ".pdf":
        pdf_options = Metadata.model_validate(overrides)
        embedded = _pdf(raw, sections, pdf_options.model_dump(), pages)
    elif ext == ".docx":
        embedded = _docx(raw, sections)
    else:
        value = raw.decode("utf-8-sig")
        value_pages = value.split("\f")
        for i, page in enumerate(value_pages, 1):
            sections.lines(page, printed_page=i if len(value_pages) > 1 else None)
        if ext in {".md", ".markdown"}:
            embedded = {"title": next((p.section.split(" / ")[0] for p in sections.parts if p.section), None)}

    if not sections.parts:
        raise ValueError("Không tìm thấy văn bản để import.")
    metadata = Metadata.model_validate({**{k: v for k, v in embedded.items() if v not in (None, "")}, **overrides})
    if metadata.source_type not in SOURCE_TYPES:
        raise ValueError(f"source_type không được hỗ trợ: {metadata.source_type}")
    if metadata.first_printed_page is not None and ext != ".pdf":
        raise ValueError("first_printed_page chỉ áp dụng PDF.")
    if metadata.zone_id is None and (metadata.topic_id or metadata.item_id):
        raise ValueError("topic_id và item_id cần zone_id.")
    if set(metadata.section_scopes) - {part.section for part in sections.parts}:
        raise ValueError("section_scopes chứa tên mục không có trong văn bản.")
    metadata.title = metadata.title or path.stem.replace("_", " ")
    metadata.language = metadata.language or detect_language(" ".join(p.text for p in sections.parts)[:10000])
    chunks = chunks_for(sections.parts, max_chars)
    # Bản sao đổi tên/đổi metadata vẫn có cùng nội dung. Vị trí trích dẫn thuộc revision.
    content_hash = digest(" ".join(p.text for p in sections.parts).encode())
    identity = checksum(["key", metadata.key] if metadata.key else ["path", str(path.resolve())])
    values = metadata.model_dump(exclude={"accessed_at", "existing_source_id", "section_scopes"})
    values.update(metadata.model_dump(include={"accessed_at", "existing_source_id", "section_scopes"}, exclude_defaults=True))
    revision = checksum([FORMAT_VERSION, values, [asdict(c) for c in chunks]])
    return Parsed(path, metadata, identity, file_hash, input_hash, content_hash, revision, chunks, pages)


_PROVISION = re.compile(r"(?:Article|Articles|Điều|Paragraph|Đoạn)\s+\d+[\w,–-]*(?:\s*(?:,|–|-|đến|and|to)\s*\d+\w*)*$")


def provision_of(section: str | None) -> str | None:
    """Điều/đoạn của văn kiện khi tên mục (phần cuối) có dạng 'Article 6', 'Điều 3 đến 5', 'Paragraph 7'."""
    if not section:
        return None
    match = _PROVISION.search(section.split(" / ")[-1].strip())
    return match.group(0)[:64] if match else None


def chunk_rows(doc: Parsed, source_id: str) -> dict[str, dict]:
    rows = {}
    for part in doc.chunks:
        chunk_id = "KC-" + checksum([source_id, asdict(part)])[:45]
        rows[chunk_id] = dict(chunk_id=chunk_id, source_id=source_id, source_title=doc.metadata.title,
                              source_type=doc.metadata.source_type, language=doc.metadata.language,
                              title=part.section or doc.metadata.title, category="imported_document",
                              chapter=part.section.split(" / ")[0] if part.section else None, section=part.section,
                              pdf_page=part.pdf_page, printed_page=part.printed_page,
                              provision=provision_of(part.section), content=part.text, folded=fold(part.text), image_ids=[], keywords=[],
                              confidence="unreviewed", verification_status="pending_review",
                              needs_review=True, config_id="kb-import-v1")
    return rows
