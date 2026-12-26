r"""Sửa chữ OCR của sách SRC001 bằng ba lần đọc độc lập, giữ nguyên mã đoạn, số trang và mọi liên kết.

Vào: thư mục có s{pdf:03d}_{left|right}.{best,std,sys}.txt (Tesseract với ba bộ dữ liệu tiếng Việt).
Mỗi chữ được chọn theo phiếu của ba lần đọc và chữ cũ, cộng tần suất chữ, từ ghép trong từ điển, văn bản sạch trong kho.
Chữ mới chỉ thay vào chỗ khớp với chữ cũ; không thêm, không bớt câu, nên đoạn trích và mốc trang không đổi.

    python scripts/reocr_book.py OCR_DIR --db data/museum.db data/published/museum-guide.db --json knowledge_base \\
        --lexicon Viet74K.txt [--apply]
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sqlite3
import sys
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.services.text_utils import fold, nfc  # noqa: E402

WORD = re.compile(r"\d+(?:[.,\-/]\d+)*%?|[^\W\d_]+(?:\d+)?", re.UNICODE)
ENGINES = ("best", "std", "sys")


def words(text):
    return [m[0] for m in WORD.finditer(nfc(text))]


def similar(a, b):
    return SequenceMatcher(None, a, b, autojunk=False).ratio()


def align(a, b):
    """Cặp (i, j) các chữ cùng vị trí giữa hai lần đọc."""
    fa, fb = [fold(x) for x in a], [fold(x) for x in b]
    pairs = {}
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, fa, fb, autojunk=False).get_opcodes():
        if tag == "equal" or (tag == "replace" and i2 - i1 == j2 - j1):
            for i, j in zip(range(i1, i2), range(j1, j2)):
                if tag == "equal" or similar(fa[i], fb[j]) >= 0.4:
                    pairs[i] = j
    return pairs


WEIGHT = {"best": 1.2, "std": 1.0, "sys": 1.0, "old": 1.0}


class Voter:
    """Bốn lần đọc (ba lần mới + chữ cũ) bỏ phiếu; tần suất chữ, từ ghép trong từ điển và văn bản sạch làm trọng tài."""

    def __init__(self, pages, lexicon, clean):
        from wordfreq import word_frequency
        self.pages = pages
        self.freq = lambda w: word_frequency(w, "vi")
        self.compounds, self.by_fold, self.near = set(), {}, {}
        for line in Path(lexicon).read_text(encoding="utf-8").splitlines():
            parts = nfc(line).lower().split()
            for pair in zip(parts, parts[1:]):
                self.compounds.add(pair)
        self.clean = Counter()
        for text in clean:
            ws = [w.lower() for w in words(text)]
            self.clean.update(zip(ws, ws[1:]))
        for pair in [*self.compounds, *(p for p, n in self.clean.items() if n >= 3)]:
            self.by_fold.setdefault((fold(pair[0]), fold(pair[1])), set()).add(pair)

    def pair(self, x, y):
        return (1.3 if (x, y) in self.compounds else 0) + 0.8 * math.log1p(self.clean[(x, y)])

    def context(self, prevs, w, nexts):
        return max((self.pair(p, w) for p in prevs), default=0) + max((self.pair(w, n) for n in nexts), default=0)

    def better(self, prev, old, new, nxt):
        """Chữ mới có hợp lý hơn chữ cũ trong câu này không (tần suất chữ + từ ghép với hai chữ kề)."""
        def score(phrase):
            ws = [w.lower() for w in phrase.split()]
            total = sum(max(-20.0, math.log(self.freq(w) or 1e-9)) for w in ws) / len(ws) * 0.6
            return total + self.context([prev.lower()] if prev else [], ws[0], []) + self.context([], ws[-1], [nxt.lower()] if nxt else [])
        slack = 1.2 if new[0].isupper() and old[0].isupper() else 0.0
        return score(new) + slack > score(old) + 0.3

    def read(self, key):
        reads = self.pages[key]
        base = reads["best"]
        columns = [Counter({w: WEIGHT["best"]}) for w in base]
        near = self.near[key] = {"best": {i: [w] for i, w in enumerate(base)}, "std": {}, "sys": {}, "old": {}}
        for e in ("std", "sys", "old"):
            for i, j in align(base, reads[e]).items():
                columns[i][reads[e][j]] += WEIGHT[e]
                near[e][i] = [reads[e][j]]
        out = []
        for i, votes in enumerate(columns):
            if any(re.search(r"\d", w) for w in votes):         # số: chỉ theo phiếu
                out.append(votes.most_common(1)[0][0]); continue
            prevs = [out[-1].lower()] if out else []
            nexts = [w.lower() for w in columns[i + 1]] if i + 1 < len(columns) else []
            # Cả bốn lần cùng sai dấu ("vấn để"): thêm chữ của từ ghép duy nhất khớp phần không dấu.
            top = votes.most_common(1)[0][0]
            for p in prevs:
                for x, y in self.by_fold.get((fold(p), fold(top)), ()):
                    if x == p:
                        votes.setdefault(_case(y, top), 0)
            score = {}
            for w, n in votes.items():
                f = self.freq(w.lower())
                score[w] = n + 0.45 * max(-9.0, math.log(f) if f else -22.0) + self.context(prevs, w.lower(), nexts)
                if w[0].isupper() and w[1:].islower():      # tên riêng: tần suất chữ thường không nói lên gì nhiều
                    score[w] = n + 0.15 * max(-9.0, math.log(f) if f else -22.0) + self.context(prevs, w.lower(), nexts)
            best = max(score, key=score.get)
            if best[0].isupper():       # tên riêng: ít nhất hai trong ba lần đọc mới phải cùng ra chữ này
                fresh_votes = sum(1 for e in ENGINES if any(x == best for x in self.near[key][e].get(i, ())))
                if fresh_votes < 2 and self.near[key]["old"].get(i):
                    best = self.near[key]["old"][i][0]
            out.append(best)
        return out


def _case(word, like):
    return word.upper() if like.isupper() and len(like) > 1 else word.capitalize() if like[0].isupper() else word


# Đối chiếu tay với ảnh trang sách (24/12/2026): chữ cũ đúng, không thay.
KEEP = {("Trần", "Trấn"), ("Huyên", "Huyền"), ("Nghi", "Nghĩ"), ("Nễ", "Nẽ"), ("Tân", "Tần"), ("Tiên", "Tiền"), ("Cẩm", "Cấm"),
        ("Lân", "Lần"), ("Đàng", "Đảng"), ("Thi", "Thí"), ("Thi", "Thị"), ("Lễnin", "Lénin"), ("Lời", "LỜI"), ("Điểu", "Điếu"),
        ("Đặcbiệtcon", "Đặcbiệt con"), ("PĐGD", "PĐÐGD"), ("PĐVN", "PDVN"), ("Đakróng", "Ðakróng"), ("NHẬN", "NHÂN"),
        ("Vĩtuyến", "Vituyến"), ("VỀsau", "Vểsau"), ("Hiến", "Hiển"), ("Hiển", "Hiểm"), ("HIỂN", "HIẾN"), ("Biền", "Biến")}
# Lỗi còn lại đã xem trên ảnh trang sách, sửa thẳng.
MANUAL = [(r"\b(?:Hiển|Hiểm|Hiến|Hiên|Niễn) Lương", "Hiền Lương"), (r"\bHIỂN LƯƠNG|\bHIẾN LƯƠNG", "HIỀN LƯƠNG"),
          (r"\bDốc M(?:iểu|iễu|iêu)\b", "Dốc Miếu"), (r"\b(?:Cổn|Oổn|Cồổn) (?=Tiên|Cỏ)", "Cồn "), (r"\bCồn Tiền\b", "Cồn Tiên"),
          (r"\bBi(?:ề|ế|ể)n phòng\b", "Biên phòng"), (r"\bHu[ẻểề]\b(?=[,.;)\]])", "Huế"), (r"\bĐá Đ(?:ão|o|ẻo)\b", "Đá Đẽo"),
          (r"\bXuân M(?:ỹy|y|ÿ)\b", "Xuân Mỵ"), (r"\bT[âầ]n L(?:àm|âm)\b", "Tân Lâm"), (r"\bV[ĩi]tuyến\b", "Vĩ tuyến"),
          (r"\bVỀsau\b|\bVểsau\b", "Về sau"), (r"\bLễnin\b|\bLénin\b", "Lênin"), (r"\b615, 895\b", "815, 895"),
          (r"\bchính quyển\b", "chính quyền"), (r"\bvấn để\b", "vấn đề"), (r"\bBình Trị Thi(?:ề|ê)n\b", "Bình Trị Thiên"),
          (r"\bSựra\b", "Sự ra"), (r"\bNhậnxét\b", "Nhận xét"), (r"\bBến Tát\b", "Bến Tắt"), (r"\b[TI]ĐĐ\b", "tlđd"),
          (r"\bkhu phi quần sự\b", "khu phi quân sự"),
          (r"\btỉnh thần\b", "tinh thần"), (r"\bmi[ểễ]n (?=Nam|Bắc|núi)", "miền "), (r"\b(hai) miển\b", r"\1 miền"),
          (r"\bquyển (?=lợi|tự|dân chủ|kiểm)", "quyền "), (r"\bđổn (?=[Cc]ông an|cảnh sát|Hiền|Cửa|Xuân|Cát)", "đồn "),
          (r"\bquần đội\b", "quân đội"), (r"\bbắt đẩu\b", "bắt đầu"), (r"\bđấu tranh chống Xiy\b", "đấu tranh chống Mỹ"),
          (r"“Đầu tranh chống Xiy", "“Đấu tranh chống Mỹ"), (r"\bchỉ tiết\b", "chi tiết"), (r"\bchi viện\b", "chi viện"), (r"\bNgô Đình Diện\b", "Ngô Đình Diệm")]


def manual(text):
    for pattern, fixed in MANUAL:
        text = re.sub(pattern, fixed, text)
    return text


def _allowed(old, new):
    """Không đổi con số, không dính số chú thích vào chữ; số được soát tay riêng."""
    if (old, new) in KEEP:
        return False
    if re.search(r"\d", old + new) or (old.isupper() and len(old) <= 5 and old.isascii()):
        return False                                            # số, số La Mã, chữ viết tắt
    return not (old.isascii() and new.isascii() and len(old) > 4)  # tên và chữ nước ngoài


def patch(text, fresh, voter):
    """Thay chữ trong `text` bằng chữ mới khớp vị trí. Giữ nguyên dấu câu, xuống dòng và thứ tự."""
    text = nfc(text)
    spans = list(WORD.finditer(text))
    old = [m[0] for m in spans]
    fo, fn = [fold(x) for x in old], [fold(x) for x in fresh]
    edits = []
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, fo, fn, autojunk=False).get_opcodes():
        if tag == "equal":
            edits += [(i, i + 1, fresh[j]) for i, j in zip(range(i1, i2), range(j1, j2))
                      if old[i] != fresh[j] and _allowed(old[i], fresh[j])]
        elif tag == "replace" and i2 - i1 <= 4 and j2 - j1 <= 6:
            a, b = " ".join(fo[i1:i2]), " ".join(fn[j1:j2])
            if i2 - i1 == j2 - j1:
                edits += [(i, i + 1, fresh[j]) for i, j in zip(range(i1, i2), range(j1, j2))
                          if similar(fo[i], fn[j]) >= 0.5 and _allowed(old[i], fresh[j])]
            elif (a.replace(" ", "") == b.replace(" ", "") and not re.search(r"\d", a + b)):
                edits.append((i1, i2, " ".join(fresh[j1:j2])))
    edits = [(a, b, new) for a, b, new in edits
             if new.count(" ") >= b - a - 1 and voter.better(old[a - 1] if a else "", " ".join(old[a:b]), new, old[b] if b < len(old) else "")]
    for i1, i2, new in reversed(edits):
        text = text[:spans[i1].start()] + new + text[spans[i2 - 1].end():]
    for pattern, fixed in MANUAL:
        text = re.sub(pattern, fixed, text)
    return text, [(" ".join(old[a:b]), new) for a, b, new in edits]


def load(directory, old_pages):
    pages = {}
    for f in sorted(directory.glob("s*_*.best.txt")):
        m = re.match(r"s(\d+)_(left|right)", f.name)
        reads = {}
        for e in ENGINES:
            raw = nfc((directory / f.name.replace(".best.", f".{e}.")).read_text(encoding="utf-8"))
            raw = re.sub(r"(\w)-\n\s*(\w)", r"\1-\2", raw)
            reads[e] = words(raw)
        key = (int(m[1]), m[2])
        reads["old"] = words(old_pages.get(key, ""))
        pages[key] = reads
    return pages


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("ocr", type=Path)
    p.add_argument("--db", type=Path, nargs="+", default=[])
    p.add_argument("--json", type=Path, required=True)
    p.add_argument("--lexicon", type=Path, required=True, help="Danh sách từ tiếng Việt, mỗi dòng một từ (vd. Viet74K.txt)")
    p.add_argument("--apply", action="store_true")
    p.add_argument("--log", type=Path)
    a = p.parse_args()
    old_pages = {(pg["pdf_page"], pg["side"]): pg.get("ocr_text") or ""
                 for pg in json.loads((a.json / "pages.json").read_text(encoding="utf-8")) if pg["source_id"] == "SRC001"}
    clean = [r[0] for path in a.db for r in sqlite3.connect(path).execute(
        "select content from chunks where source_id!='SRC001' and language='vi'")]
    voter = Voter(load(a.ocr, old_pages), a.lexicon, clean)
    fresh = {key: voter.read(key) for key in voter.pages}
    stream = lambda x, y: [w for n in range(x, y + 1) for side in ("left", "right") for w in fresh.get((n, side), [])]  # noqa: E731
    changes, done, names = Counter(), {}, []

    def fix(chunk_id, content, first, last):
        if chunk_id not in done:
            new, edits = patch(content, stream(first, last or first), voter)
            done[chunk_id] = new
            changes.update(edits)
            for x, y in edits:
                if y[:1].isupper():
                    at = new.find(y)
                    names.append(f"{chunk_id} p{first}\t{x}→{y}\t…{new[max(0, at - 30):at + len(y) + 25]}…".replace("\n", " "))
        return done[chunk_id]

    for path in a.db:
        db = sqlite3.connect(path)
        rows = db.execute("select chunk_id,content,pdf_page,pdf_page_end,section from chunks where source_id='SRC001' "
                          "and verification_status='ocr_unverified' and pdf_page is not null").fetchall()
        n = 0
        for cid, content, first, last, section in rows:
            new = fix(cid, content, first, last)
            sec = patch(section, stream(max(1, first - 12), last or first), voter)[0] if section else section
            if (new, sec) != (content, section):
                n += 1
                db.execute("update chunks set content=?, folded=?, section=? where chunk_id=?", (new, fold(new), sec, cid))
        columns = [c[1] for c in db.execute("pragma table_info(events)") if "CHAR" in c[2].upper() or "TEXT" in c[2].upper()]
        for row in db.execute(f"select rowid,{','.join(columns)} from events").fetchall():
            for name, value in zip(columns, row[1:]):
                if isinstance(value, str) and manual(value) != value and "id" not in name:
                    db.execute(f"update events set {name}=? where rowid=?", (manual(value), row[0]))
        print(f"{path}: sửa {n}/{len(rows)} đoạn")
        db.commit() if a.apply else db.rollback()
        db.close()
    if a.apply:
        f = a.json / "events.json"          # dòng thời gian trích lại chữ sách
        f.write_text(manual(f.read_text(encoding="utf-8")), encoding="utf-8")
        f = a.json / "chunks.json"
        data = json.loads(f.read_text(encoding="utf-8"))
        for c in data:
            if c["chunk_id"] in done:
                c["content"] = done[c["chunk_id"]]
                if c.get("folded"):
                    c["folded"] = fold(c["content"])
        f.write_text(json.dumps(data, ensure_ascii=False, indent=1 if "\n " in f.read_text(encoding="utf-8")[:50] else None), encoding="utf-8")
        f = a.json / "pages.json"
        data = json.loads(f.read_text(encoding="utf-8"))
        for pg in data:
            if pg["source_id"] == "SRC001" and pg.get("ocr_text"):
                pg["ocr_text"] = patch(pg["ocr_text"], fresh.get((pg["pdf_page"], pg["side"]), []), voter)[0]
        f.write_text(json.dumps(data, ensure_ascii=False, indent=1 if "\n " in f.read_text(encoding="utf-8")[:50] else None), encoding="utf-8")
    print(f"{sum(changes.values())} chữ được sửa, {len(changes)} cặp khác nhau")
    if a.log:
        a.log.with_suffix(".names.txt").write_text("\n".join(dict.fromkeys(names)), encoding="utf-8")
        a.log.write_text("\n".join(f"{n}\t{x}\t{y}" for (x, y), n in changes.most_common()), encoding="utf-8")


if __name__ == "__main__":
    main()
