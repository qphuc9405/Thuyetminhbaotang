#!/usr/bin/env python3
"""Sơ đồ high-level system overview theo bố cục hình mẫu của người dùng.
Một nguồn dữ liệu cho cả file .drawio (có lồng khối cha-con) và ảnh PNG xem trước."""
import math
import sys
from xml.sax.saxutils import escape

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
PW, PH = 1460, 1105

N = {}      # id -> element
ORDER = []


def el(i, x, y, w, h, kind, fill="#fff", stroke="#333", dashed=False, title="", lines=(), parent=None,
       icon=None, fc="#111", fs=11, bold=False):
    N[i] = dict(id=i, x=x, y=y, w=w, h=h, kind=kind, fill=fill, stroke=stroke, dashed=dashed, title=title,
                lines=list(lines), parent=parent, icon=icon, fc=fc, fs=fs, bold=bold)
    ORDER.append(i)


def absxy(i):
    e = N[i]
    if e["parent"]:
        px, py = absxy(e["parent"])
        return px + e["x"], py + e["y"]
    return e["x"], e["y"]


# ---------- màu ----------
C = dict(
    users=("#dbeafe", "#2f6db5", "#eaf3ff"),
    ui=("#e6dcfa", "#7a5cc7", "#f3edff"),
    api=("#dfe6f1", "#6b7fa3", "#f1f4f9"),
    voice=("#d9e8fb", "#4a86d6", "#eef5ff"),
    biz=("#ffe3c8", "#e08a2e", "#fff3e6"),
    kb=("#d8f0d2", "#5fa84f", "#eef9eb"),
    chan=("#f6e6c8", "#c49a45", "#a6711c"),
    plat=("#dccff5", "#7a5cc7", "#f4efff"),
    eva=("#e6e6e6", "#8a8a8a", "#ffffff"),
    banner="#1d4e7a",
)

# ---------- khung & banner ----------
el("sys", 265, 62, 1163, 558, "boundary", fill="#fcfcfc", stroke="#333", dashed=True)
el("top", 510, 12, 590, 58, "banner", fill=C["banner"], title="Hệ thống Trợ lý ảo Vĩ tuyến 17", fc="#fff", fs=20, bold=True)

# ---------- 1. Người dùng ----------
f, s, cf = C["users"]
el("b1", 20, 120, 185, 445, "block", f, s, title="Người dùng\nhệ thống", fs=14)
el("u1", 12, 66, 161, 118, "card", cf, s, lines=["Khách", "tham quan", "(vi / en / zh)"], parent="b1", icon="actor")
el("u2", 12, 194, 161, 118, "card", cf, s, True, lines=["Nhân viên soát vé", "(dự kiến)"], parent="b1", icon="actor")
el("u3", 12, 322, 161, 118, "card", cf, s, lines=["Quản trị viên /", "Biên tập viên"], parent="b1", icon="actor")

# ---------- 2. Giao diện ----------
f, s, cf = C["ui"]
el("b2", 282, 163, 132, 359, "block", f, s, title="Giao diện\nngười dùng\n(React Frontend)", fs=12)
el("w1", 10, 112, 112, 44, "card", cf, s, lines=["Web khách"], parent="b2")
el("w2", 10, 168, 112, 52, "card", cf, s, True, lines=["Web soát vé", "(dự kiến)"], parent="b2")
el("w3", 10, 232, 112, 52, "card", cf, s, True, lines=["Web Admin", "(dự kiến)"], parent="b2")

# ---------- 3. API ----------
f, s, cf = C["api"]
el("b3", 442, 163, 94, 359, "block", f, s, title="", fs=12)
el("api_ic", 22, 18, 50, 34, "icon", "#fff", "#444", icon="cloud", parent="b3")
el("api_tx", 4, 62, 86, 90, "text", lines=["Luồng", "dữ liệu /", "API"], parent="b3", fs=12)
el("api_tx2", 4, 170, 86, 80, "text", lines=["FastAPI", "Auth & roles", "(dự kiến)"], parent="b3", fs=11)

# ---------- 4. Thuyết minh & trợ lý ----------
f, s, cf = C["voice"]
el("b4", 602, 93, 553, 145, "block", f, s, title="Hệ thống thuyết minh & trợ lý ảo", fs=14)
el("c4a", 15, 50, 268, 78, "card", cf, s, lines=["Thuyết minh", "văn bản + giọng nói"], parent="b4", icon="tri")
el("c4b", 298, 50, 240, 78, "card", cf, s, lines=["Chatbot AI", "đa ngôn ngữ (vi/en/zh)"], parent="b4", icon="chat")

# ---------- 5. Nghiệp vụ ----------
f, s, cf = C["biz"]
el("b5", 602, 258, 553, 159, "block", f, s, title="Xử lý nghiệp vụ & điều hướng tham quan", fs=14)
cw = 128
for k, (i, ln, d, ic) in enumerate([
        ("c5a", ["Quản lý", "khu vực /", "hiện vật"], False, "hex"),
        ("c5b", ["Điều hướng bản đồ", "(2D zoom; 3D/2.5D", "dự kiến)"], False, None),
        ("c5c", ["Kịch bản", "tham quan"], False, None),
        ("c5d", ["Bán vé &", "soát vé", "(dự kiến)"], True, "card")]):
    el(i, 8 + k * (cw + 8), 48, cw, 100, "card", cf, s, d, lines=ln, parent="b5", icon=ic)

# ---------- 6. Tri thức ----------
f, s, cf = C["kb"]
el("b6", 602, 440, 553, 157, "block", f, s, title="Quản lý tri thức / dữ liệu", fs=14)
for k, (i, ln, d, ic) in enumerate([
        ("c6a", ["Import", "Knowledge Base", "(OCR, anchor)"], False, "cyl"),
        ("c6b", ["Kiểm duyệt", "nội dung", "(dự kiến)"], True, None),
        ("c6c", ["Truy xuất", "tư liệu (RAG)"], False, "doc")]):
    el(i, 15 + k * 179, 48, 170, 98, "card", cf, s, d, lines=ln, parent="b6", icon=ic)

# ---------- 9. Đánh giá ----------
f, s, cf = C["eva"]
el("b9", 1200, 163, 215, 395, "block", f, s, title="Đánh giá &\nkết quả", fs=15)
el("ev_ic", 78, 82, 60, 48, "icon", "#fff", "#333", icon="bars", parent="b9")
el("ev_tx", 10, 150, 195, 110, "card", "#fff", "#aaa", lines=["Kết quả: trả lời AI,", "thuyết minh,", "nội dung hiển thị,", "báo cáo quản trị"], parent="b9")
el("ev_tx2", 10, 272, 195, 112, "card", "#fff", "#aaa", lines=["Đã có: pytest 109,", "vitest 25, retrieval", "eval, image eval", "Chưa đo: chất lượng", "LLM và TTS"], parent="b9", fs=10.5)

# ---------- 7. Kênh giao tiếp ----------
f, s, pc = C["chan"]
el("b7", 252, 672, 1168, 80, "block", f, s, title="", fs=14)
el("ch_t", 80, 22, 220, 36, "text", lines=["Kênh giao tiếp"], parent="b7", fs=16, bold=True)
el("p1", 305, 14, 240, 52, "pill", pc, "#7a4f10", lines=["REST API", "(proxy /mg)"], parent="b7", fc="#fff", fs=13, bold=True)
el("p2", 581, 14, 254, 52, "pill", "#e9d7b3", "#a6711c", True, lines=["WebSocket", "(dự kiến)"], parent="b7", fs=13, bold=True)
el("p3", 875, 14, 258, 52, "pill", pc, "#7a4f10", lines=["Speech API", "(TTS)"], parent="b7", fc="#fff", fs=13, bold=True)

# ---------- 8. Nền tảng ----------
f, s, cf = C["plat"]
el("b8", 240, 802, 1183, 183, "block", f, s, title="Nền tảng dữ liệu và dịch vụ", fs=15)
cards8 = [("c8a", ["FastAPI", "Backend"], False, "hex"),
          ("c8b", ["SQLite", "Database"], False, "cyl"),
          ("c8c", ["LLM Service", "(Ollama Cloud)"], False, None),
          ("c8d", ["TTS", "(ElevenLabs)"], False, "tri"),
          ("c8e", ["Kho tư liệu số", "(sách, ảnh, bài báo)"], False, "doc"),
          ("c8f", ["Media", "Ảnh"], False, None),
          ("c8g", ["Ticket DB &", "thanh toán", "(dự kiến)"], True, "cyl")]
for k, (i, ln, d, ic) in enumerate(cards8):
    el(i, 14 + k * 168, 58, 160, 100, "card", cf, s, d, lines=ln, parent="b8", icon=ic)

# ---------- chú giải & banner dưới ----------
el("lg1", 20, 996, 110, 26, "card", "#fff", "#333", lines=["Đã xây dựng"], fs=11)
el("lg2", 140, 996, 110, 26, "card", "#fff", "#333", True, lines=["Dự kiến"], fs=11)
el("bot", 12, 1035, 1426, 60, "banner", fill=C["banner"], title="High-level System Overview – Bảo tàng Vĩ tuyến 17", fc="#fff", fs=22, bold=True)

# ---------- huy hiệu ----------
BADGES = [(110, 112, "1"), (348, 156, "2"), (489, 156, "3"), (633, 118, "4"), (637, 284, "5"),
          (637, 465, "6"), (295, 703, "7"), (280, 832, "8"), (1308, 163, "9")]

# ---------- mũi tên ----------
E = []


def fr(bid, ax=None, ay=None):
    """đổi toạ độ tuyệt đối thành tỉ lệ trong khối bid"""
    x0, y0 = absxy(bid)
    e = N[bid]
    return ((ax - x0) / e["w"] if ax is not None else None, (ay - y0) / e["h"] if ay is not None else None)


def edge(a, b, ex, ey, nx, ny, both=False, dashed=False, label="", route="auto"):
    E.append(dict(a=a, b=b, ex=ex, ey=ey, nx=nx, ny=ny, both=both, dashed=dashed, label=label, route=route))


edge("b1", "b2", 1, .5, 0, .5, label="Yêu cầu /\ntương tác")
edge("b2", "b3", 1, .5, 0, .5, both=True)
edge("b3", "b4", 1, fr("b3", ay=172)[1], 0, fr("b4", ay=172)[1])
edge("b3", "b5", 1, fr("b3", ay=347)[1], 0, fr("b5", ay=347)[1])
edge("b3", "b6", 1, fr("b3", ay=517)[1], 0, fr("b6", ay=517)[1])
edge("b5", "b9", 1, fr("b5", ay=347)[1], 0, fr("b9", ay=347)[1])
edge("b4", "b7", 1, fr("b4", ay=172)[1], fr("b7", ax=1178)[0], 0, route="hv")
edge("b2", "b7", fr("b2", ax=348)[0], 1, fr("b7", ax=348)[0], 0)
edge("b3", "b7", .5, 1, fr("b7", ax=489)[0], 0)
edge("b6", "b7", fr("b6", ax=882)[0], 1, fr("b7", ax=882)[0], 0, both=True)
for x in (450, 682, 882, 1260):
    edge("b8", "b7", fr("b8", ax=x)[0], 0, fr("b7", ax=x)[0], 1, both=True)


# =================== draw.io XML ===================
def html(e):
    parts = []
    if e["title"]:
        parts += ["<b>%s</b>" % escape(t) for t in e["title"].split("\n")]
    parts += [escape(t) for t in e["lines"]]
    if e["bold"] and not e["title"]:
        parts = ["<b>%s</b>" % p for p in parts]
    return "<br>".join(parts)


ICON_STYLE = {
    "cyl": "shape=cylinder3;boundedLbl=1;backgroundOutline=1;size=5;",
    "doc": "shape=document;boundedLbl=1;",
    "chat": "shape=callout;size=6;base=8;position=0.3;position2=0.15;perimeter=calloutPerimeter;",
    "hex": "shape=hexagon;perimeter=hexagonPerimeter2;size=0.25;",
    "tri": "triangle;direction=east;",
    "cloud": "ellipse;shape=cloud;",
    "actor": "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;outlineConnect=0;",
    "bars": "shape=mxgraph.basic.rect;",
    "card": "shape=card;size=8;",
}


def style(e):
    k = e["kind"]
    dash = "dashed=1;dashPattern=6 4;" if e["dashed"] else ""
    base = f"html=1;whiteSpace=wrap;fillColor={e['fill']};strokeColor={e['stroke']};fontColor={e['fc']};fontSize={e['fs']};{dash}"
    if k == "boundary":
        return base + "rounded=1;arcSize=2;strokeWidth=2;dashed=1;dashPattern=8 6;"
    if k == "banner":
        return base + "rounded=1;arcSize=30;strokeColor=none;"
    if k == "block":
        return base + "rounded=1;arcSize=5;verticalAlign=top;spacingTop=8;strokeWidth=1.6;"
    if k == "pill":
        return base + "rounded=1;arcSize=18;"
    if k == "text":
        return f"text;html=1;whiteSpace=wrap;align=center;verticalAlign=middle;fontSize={e['fs']};fontColor={e['fc']};"
    if k == "icon":
        return f"html=1;{ICON_STYLE[e['icon']]}fillColor={e['fill']};strokeColor={e['stroke']};strokeWidth=1.5;"
    if k == "card":
        extra = "rounded=1;arcSize=10;"
        if e["icon"] == "actor":
            extra += "verticalAlign=bottom;spacingBottom=4;"
        elif e["icon"]:
            extra += "spacingLeft=38;"
        return base + extra
    return base


def emit():
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']

    def add(e, parent_id, x, y):
        val = html(e) if e["kind"] != "icon" else ""
        cells.append(f'<mxCell id="{e["id"]}" value="{escape(val, {chr(34): "&quot;"})}" style="{style(e)}" '
                     f'vertex="1" parent="{parent_id}"><mxGeometry x="{x}" y="{y}" width="{e["w"]}" '
                     f'height="{e["h"]}" as="geometry"/></mxCell>')

    for i in ORDER:
        e = N[i]
        add(e, e["parent"] or "1", e["x"], e["y"])
        if e["kind"] == "card" and e["icon"]:       # biểu tượng là con của thẻ
            if e["icon"] == "actor":
                iw, ih, ix, iy = 30, 52, (e["w"] - 30) / 2, 8
            else:
                iw, ih, ix, iy = 28, 28, 8, (e["h"] - 28) / 2
            ic = dict(id=i + "_ic", x=ix, y=iy, w=iw, h=ih, kind="icon", fill="#fff", stroke="#444", icon=e["icon"],
                      lines=[], title="", parent=i, fc="#000", fs=10, bold=False, dashed=False)
            add(ic, i, ix, iy)
    for n, (cx, cy, num) in enumerate(BADGES):
        cells.append(f'<mxCell id="badge{n}" value="{num}" style="ellipse;html=1;fillColor=#111111;fontColor=#ffffff;'
                     f'strokeColor=#ffffff;fontSize=14;fontStyle=1;" vertex="1" parent="1">'
                     f'<mxGeometry x="{cx - 14}" y="{cy - 14}" width="28" height="28" as="geometry"/></mxCell>')
    for n, e in enumerate(E):
        dash = "dashed=1;dashPattern=6 4;" if e["dashed"] else ""
        st = ("edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;endArrow=classic;endFill=1;"
              + ("startArrow=classic;startFill=1;" if e["both"] else "startArrow=none;") + dash +
              f"strokeWidth=2;exitX={e['ex']:.4f};exitY={e['ey']:.4f};exitDx=0;exitDy=0;"
              f"entryX={e['nx']:.4f};entryY={e['ny']:.4f};entryDx=0;entryDy=0;fontSize=11;labelBackgroundColor=#ffffff;")
        lab = "<br>".join(escape(t) for t in e["label"].split("\n"))
        cells.append(f'<mxCell id="edge{n}" value="{escape(lab, {chr(34): "&quot;"})}" style="{st}" edge="1" parent="1" '
                     f'source="{e["a"]}" target="{e["b"]}"><mxGeometry relative="1" as="geometry"/></mxCell>')
    return ('<mxfile host="app.diagrams.net"><diagram name="High-level overview" id="hlo2">'
            f'<mxGraphModel dx="1460" dy="1100" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" '
            f'fold="1" page="1" pageScale="1" pageWidth="{PW}" pageHeight="{PH}" math="0" shadow="0">'
            '<root>' + "".join(cells) + '</root></mxGraphModel></diagram></mxfile>')


open(f"{OUT}/hlo2.drawio", "w", encoding="utf-8").write(emit())

# =================== PNG xem trước ===================
from PIL import Image, ImageDraw, ImageFont

S = 1.6
img = Image.new("RGB", (int(PW * S), int(PH * S)), "white")
d = ImageDraw.Draw(img)
FR_ = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FB_ = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_fc = {}


def F(sz, b=False):
    k = (sz, b)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FB_ if b else FR_, max(8, int(sz * S)))
    return _fc[k]


def sc(v):
    return int(round(v * S))


def dline(x0, y0, x1, y1, col, w, dash=10, gap=6):
    L = math.hypot(x1 - x0, y1 - y0)
    if L == 0:
        return
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    t = 0
    while t < L:
        e = min(t + dash, L)
        d.line([(x0 + ux * t, y0 + uy * t), (x0 + ux * e, y0 + uy * e)], fill=col, width=w)
        t += dash + gap


def drect(x0, y0, x1, y1, col, w, dash=10, gap=6):
    for a in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
        dline(*a, col, w, dash, gap)


def rrect(x, y, w, h, r, fill, stroke, dashed, lw=2):
    d.rounded_rectangle([x, y, x + w, y + h], radius=r, fill=fill, outline=None if (dashed or not stroke) else stroke, width=lw)
    if dashed and stroke:
        drect(x, y, x + w, y + h, stroke, lw, int(8 * S), int(5 * S))


def ctext(cx, cy, lines, fonts, col="#111"):
    hs = [f_.getbbox("Ag")[3] + int(3 * S) for f_ in fonts]
    y = cy - sum(hs) / 2
    for ln, f_, h in zip(lines, fonts, hs):
        d.text((cx - d.textlength(ln, font=f_) / 2, y), ln, font=f_, fill=col)
        y += h


def icon(kind, x, y, w, h, fill="#fff", stroke="#444"):
    x, y, w, h = sc(x), sc(y), sc(w), sc(h)
    lw = 2
    if kind == "cyl":
        eh = h // 4
        d.rectangle([x, y + eh // 2, x + w, y + h - eh // 2], fill=fill)
        d.ellipse([x, y + h - eh, x + w, y + h], fill=fill, outline=stroke, width=lw)
        d.rectangle([x + 1, y + eh // 2, x + w - 1, y + h - eh], fill=fill)
        d.line([x, y + eh // 2, x, y + h - eh // 2], fill=stroke, width=lw)
        d.line([x + w, y + eh // 2, x + w, y + h - eh // 2], fill=stroke, width=lw)
        d.ellipse([x, y, x + w, y + eh], fill=fill, outline=stroke, width=lw)
    elif kind == "doc":
        d.polygon([(x, y), (x + w - h // 4, y), (x + w, y + h // 4), (x + w, y + h), (x, y + h)], fill=fill, outline=stroke)
        d.line([(x + w - h // 4, y), (x + w - h // 4, y + h // 4), (x + w, y + h // 4)], fill=stroke, width=lw)
        for k in range(3):
            d.line([x + w // 5, y + h // 2 + k * h // 6, x + w * 4 // 5, y + h // 2 + k * h // 6], fill=stroke, width=1)
    elif kind == "chat":
        d.rounded_rectangle([x, y, x + w, y + h * 3 // 4], radius=h // 5, fill=fill, outline=stroke, width=lw)
        d.polygon([(x + w // 4, y + h * 3 // 4), (x + w // 8, y + h), (x + w * 5 // 12, y + h * 3 // 4)], fill=fill, outline=stroke)
        for k in range(3):
            cx = x + w * (k + 1) // 4
            d.ellipse([cx - 2, y + h * 3 // 8 - 2, cx + 2, y + h * 3 // 8 + 2], fill=stroke)
    elif kind == "hex":
        q = w // 4
        d.polygon([(x + q, y), (x + w - q, y), (x + w, y + h // 2), (x + w - q, y + h), (x + q, y + h), (x, y + h // 2)], fill=fill, outline=stroke)
    elif kind == "tri":
        d.polygon([(x, y), (x + w, y + h // 2), (x, y + h)], fill=fill, outline=stroke)
        d.arc([x + w // 2, y + h // 4, x + w + w // 3, y + h * 3 // 4], -60, 60, fill=stroke, width=lw)
    elif kind == "cloud":
        for (a, b, c, e_) in ((0, .3, .5, 1), (.25, 0, .75, .8), (.5, .25, 1, 1)):
            d.ellipse([x + a * w, y + b * h, x + c * w, y + e_ * h], fill=fill, outline=stroke, width=lw)
        for (a, b, c, e_) in ((0, .3, .5, 1), (.25, 0, .75, .8), (.5, .25, 1, 1)):
            d.ellipse([x + a * w + 2, y + b * h + 2, x + c * w - 2, y + e_ * h - 2], fill=fill)
        ctext(x + w / 2, y + h * .6, ["API"], [F(10, True)])
    elif kind == "actor":
        cx = x + w // 2
        r = h // 6
        d.ellipse([cx - r, y, cx + r, y + 2 * r], outline=stroke, width=lw)
        d.line([cx, y + 2 * r, cx, y + h * 2 // 3], fill=stroke, width=lw)
        d.line([cx - w // 2, y + h // 3, cx + w // 2, y + h // 3], fill=stroke, width=lw)
        d.line([cx, y + h * 2 // 3, cx - w // 3, y + h], fill=stroke, width=lw)
        d.line([cx, y + h * 2 // 3, cx + w // 3, y + h], fill=stroke, width=lw)
    elif kind == "bars":
        for k, hh in enumerate((.35, .55, .8)):
            bx = x + k * w // 3 + 4
            d.rectangle([bx, y + h - h * hh, bx + w // 3 - 8, y + h], fill="#2c4a70")
        d.line([x, y + h * .5, x + w * .5, y + h * .3, x + w, y + h * .05], fill="#2c4a70", width=3)
    elif kind == "card":
        d.polygon([(x + w // 4, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y + h // 4)], fill=fill, outline=stroke)


for i in ORDER:
    e = N[i]
    ax, ay = absxy(i)
    x, y, w, h = sc(ax), sc(ay), sc(e["w"]), sc(e["h"])
    k = e["kind"]
    if k == "boundary":
        d.rounded_rectangle([x, y, x + w, y + h], radius=sc(6), fill=e["fill"])
        drect(x, y, x + w, y + h, "#333", 3, int(12 * S), int(8 * S))
    elif k == "banner":
        d.rounded_rectangle([x, y, x + w, y + h], radius=h // 2 if h < 70 else sc(18), fill=e["fill"])
        ctext(x + w / 2, y + h / 2, [e["title"]], [F(e["fs"], True)], col="#fff")
    elif k == "block":
        rrect(x, y, w, h, sc(12), e["fill"], e["stroke"], e["dashed"], 3)
        if e["title"]:
            tl = e["title"].split("\n")
            ctext(x + w / 2, y + sc(10) + len(tl) * sc(e["fs"] + 3) / 2, tl, [F(e["fs"], True)] * len(tl))
    elif k == "pill":
        rrect(x, y, w, h, sc(12), e["fill"], e["stroke"], e["dashed"], 2)
        ctext(x + w / 2, y + h / 2, e["lines"], [F(e["fs"], j == 0) for j in range(len(e["lines"]))], col=e["fc"])
    elif k == "text":
        ctext(x + w / 2, y + h / 2, e["lines"], [F(e["fs"], e["bold"]) for _ in e["lines"]], col=e["fc"])
    elif k == "icon":
        icon(e["icon"], ax, ay, e["w"], e["h"], e["fill"], e["stroke"])
    elif k == "card":
        rrect(x, y, w, h, sc(8), e["fill"], e["stroke"], e["dashed"], 2)
        fs = e["fs"]
        if e["icon"] == "actor":
            icon("actor", ax + (e["w"] - 30) / 2, ay + 8, 30, 52)
            ctext(x + w / 2, y + h - sc(30), e["lines"], [F(fs, j == 0) for j in range(len(e["lines"]))])
        elif e["icon"]:
            icon(e["icon"], ax + 8, ay + (e["h"] - 28) / 2, 28, 28)
            ctext(x + sc(38) + (w - sc(38)) / 2, y + h / 2, e["lines"], [F(fs, j == 0 and len(e["lines"]) > 1) for j in range(len(e["lines"]))])
        else:
            ctext(x + w / 2, y + h / 2, e["lines"], [F(fs, j == 0 and len(e["lines"]) > 1) for j in range(len(e["lines"]))])


def pt(bid, fx, fy_):
    ax, ay = absxy(bid)
    return ax + fx * N[bid]["w"], ay + fy_ * N[bid]["h"]


def ahead(x, y, ux, uy, col="#222"):
    s_ = 10 * S
    px, py = -uy, ux
    d.polygon([(x, y), (x - ux * s_ + px * s_ * .45, y - uy * s_ + py * s_ * .45),
               (x - ux * s_ - px * s_ * .45, y - uy * s_ - py * s_ * .45)], fill=col)


for e in E:
    x0, y0 = pt(e["a"], e["ex"], e["ey"])
    x1, y1 = pt(e["b"], e["nx"], e["ny"])
    X0, Y0, X1, Y1 = sc(x0), sc(y0), sc(x1), sc(y1)
    if abs(Y0 - Y1) < 2 or abs(X0 - X1) < 2:
        segs = [(X0, Y0, X1, Y1)]
    elif e["route"] == "hv":
        segs = [(X0, Y0, X1, Y0), (X1, Y0, X1, Y1)]
    else:
        mx = (X0 + X1) // 2
        segs = [(X0, Y0, mx, Y0), (mx, Y0, mx, Y1), (mx, Y1, X1, Y1)]
    for sg in segs:
        (dline(*sg, "#222", 3, 10, 6) if e["dashed"] else d.line(sg, fill="#222", width=3))
    sx, sy, ex_, ey_ = segs[-1]
    L = math.hypot(ex_ - sx, ey_ - sy) or 1
    ahead(ex_, ey_, (ex_ - sx) / L, (ey_ - sy) / L)
    if e["both"]:
        sx, sy, ex_, ey_ = segs[0]
        L = math.hypot(ex_ - sx, ey_ - sy) or 1
        ahead(sx, sy, (sx - ex_) / L, (sy - ey_) / L)
    if e["label"]:
        ls = e["label"].split("\n")
        mx, my = (X0 + X1) / 2, (Y0 + Y1) / 2 - sc(18)
        wmax = max(d.textlength(t, font=F(11)) for t in ls)
        d.rectangle([mx - wmax / 2 - 3, my - sc(8) * len(ls) - 2, mx + wmax / 2 + 3, my + sc(8) * len(ls) - sc(6)], fill="white")
        ctext(mx, my - sc(3), ls, [F(11)] * len(ls))

for cx, cy, num in BADGES:
    d.ellipse([sc(cx - 14), sc(cy - 14), sc(cx + 14), sc(cy + 14)], fill="#111", outline="white", width=2)
    ctext(sc(cx), sc(cy), [num], [F(14, True)], col="white")

img.save(f"{OUT}/hlo2_preview.png")
print("ok", len(N), "elements", len(E), "edges")
