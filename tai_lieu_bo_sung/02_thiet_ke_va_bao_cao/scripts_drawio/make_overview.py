#!/usr/bin/env python3
"""Sinh sơ đồ high-level system overview: file .drawio (mxGraph XML) + PNG xem trước.
Một nguồn dữ liệu (BOXES/EDGES) cho cả hai đầu ra, để hai bên khớp nhau."""
import sys
from xml.sax.saxutils import escape

OUT = sys.argv[1] if len(sys.argv) > 1 else "."

# (id, x, y, w, h, title, body, fill, stroke, dashed, kind)
# kind: box | sub | vertical | group | text | boundary
B = []


def box(i, x, y, w, h, title, body, fill, stroke, dashed=False, kind="box"):
    B.append(dict(id=i, x=x, y=y, w=w, h=h, title=title, body=body,
                  fill=fill, stroke=stroke, dashed=dashed, kind=kind))


BLUE = ("#dae8fc", "#6c8ebf")
GREY = ("#eeeeee", "#666666")
GREEN = ("#d5e8d4", "#82b366")
YEL = ("#fff2cc", "#d6b656")
ORG = ("#ffe6cc", "#d79b00")
PUR = ("#e1d5e7", "#9673a6")
TEAL = ("#d0ecec", "#2f8f8f")
RED = ("#f8cecc", "#b85450")
TAN = ("#ede0cc", "#a68a64")
WHITE = ("#ffffff", "#6c8ebf")

# --- khung hệ thống ---
box("sys", 260, 40, 1030, 750, "", "", "#fafafa", "#333333", True, "boundary")

# --- người dùng ---
box("u1", 90, 145, 50, 80, "Khách tham quan", "(vi / en / zh)", "#fff", "#333", False, "actor")
# Nhân viên soát vé gộp vào Admin (quyết định 06/12/2026): chỉ hai loại người dùng, Khách tham quan và Admin (tối đa 2).
box("u3", 90, 520, 50, 80, "Admin", "(tối đa 2, kiêm soát vé)", "#fff", "#333", False, "actor")

# --- 3 web ---
box("w1", 290, 90, 200, 190, "Web khách", "", *BLUE, False)
box("w1a", 300, 122, 180, 84, "", "Bản đồ Thuyết minh (zoom,\nphòng trưng bày) + App\nchat, ảnh, timeline, mẩu chuyện",
    "#ffffff", BLUE[1], False, "sub")
box("w1b", 300, 214, 180, 56, "", "Mua vé online\n(dự kiến)", "#ffffff", BLUE[1], True, "sub")
box("w2", 290, 370, 200, 130, "Màn soát vé (Web Admin)", "Admin quét mã QR, kiểm tra vé,\nxác nhận vào cổng", *BLUE, True)
box("w3", 290, 590, 200, 190, "Web Admin", "Đăng nhập, phân quyền\nQuản lý nguồn, ảnh, mẩu chuyện\nDuyệt nội dung trước khi công khai\nXem analytics, báo cáo test\n(dự kiến)", *BLUE, True)

# --- gateway ---
box("gw", 540, 90, 120, 690, "API Gateway  ·  FastAPI  ·  Auth & roles (dự kiến)", "", *GREY, False, "vertical")

# --- services ---
box("s1", 710, 90, 330, 220, "Guide / RAG service", "", *GREEN, False)
box("s1a", 730, 124, 290, 56, "", "Truy hồi: BM25 + char-TFIDF + RRF\n+ evidence gate", "#fff", GREEN[1], False, "sub")
box("s1b", 730, 190, 290, 44, "", "Sinh câu trả lời: LLM + answer profile", "#fff", GREEN[1], False, "sub")
box("s1c", 730, 244, 290, 54, "", "Kiểm tra trích dẫn bằng code\n(fallback trích xuất khi không có LLM)", "#fff", GREEN[1], False, "sub")
box("s2", 710, 340, 330, 100, "Content / CMS service", "nháp → duyệt → công khai\nkiểm anchor trước khi công khai\n(dự kiến)", *YEL, True)
box("s3", 710, 470, 330, 110, "Ticketing service", "đơn hàng · vé QR · check-in\nmỗi vé chỉ dùng một lần\n(dự kiến)", *ORG, True)
box("s4", 710, 610, 330, 170, "Analytics & Evaluation", "Đã có: pytest 109, vitest 25, retrieval eval,\nimage eval, kiểm tra anchor\nDự kiến: log câu hỏi, dashboard\nChưa đo: chất lượng LLM và TTS", *PUR, False)

# --- dữ liệu ---
box("d1", 1090, 90, 170, 220, "Kho tri thức", "SQLite + JSON\n19 nguồn · 683 chunk\n65 ảnh · 31 sự kiện\n10 mẩu chuyện\n56 hiện vật", *TEAL, False)
box("d2", 1090, 340, 170, 100, "Pipeline nạp dữ liệu", "OCR sách · chunk\nxác minh anchor\n(hiện chạy bằng script)", *RED, False)
box("d3", 1090, 470, 170, 110, "Ticket DB", "đơn hàng · vé\nlượt check-in\n(dự kiến)", *TEAL, True)

# --- nguồn gốc ---
box("src", 1330, 290, 170, 200, "Nguồn dữ liệu gốc", "", *WHITE, False, "group")
box("src1", 1342, 324, 146, 40, "", "Sách «Đôi bờ giới tuyến»", "#fff", WHITE[1], False, "sub")
box("src2", 1342, 372, 146, 52, "", "Ảnh lưu trữ\n(Archive_2, Archive_4)", "#fff", WHITE[1], False, "sub")
box("src3", 1342, 432, 146, 44, "", "3 bài báo + bài web", "#fff", WHITE[1], False, "sub")

# --- kênh & ngoài ---
box("ch", 260, 840, 1030, 50, "Kênh giao tiếp", "REST / HTTPS  ·  proxy /mg  ·  phát âm thanh (TTS)", *TAN, False, "channel")
ext = [("e1", "Ollama Cloud", "gpt-oss:120b-cloud", False),
       ("e2", "ElevenLabs", "Text-to-speech", False),
       ("e3", "Nguồn web", "WEB001–008", False),
       ("e4", "Cổng thanh toán", "(dự kiến)", True),
       ("e5", "Email / SMS", "gửi vé (dự kiến)", True)]
for k, (i, t, b, d) in enumerate(ext):
    box(i, 270 + k * 210, 970, 190, 70, t, b, *PUR, d)
box("t14", 30, 985, 200, 40, "", "Dịch vụ bên ngoài", "#fff", "#fff", False, "text")

# --- huy hiệu số ---
BADGES = [("u1", "1"), ("u3", "1"), ("w1", "2"), ("w2", "3"), ("w3", "4"), ("gw", "5"),
          ("s1", "6"), ("s2", "7"), ("s3", "8"), ("s4", "9"), ("d1", "10"), ("d2", "11"), ("d3", "12"),
          ("ch", "13"), ("t14", "14"), ("src", "15")]

# --- mũi tên ---
E = []


def edge(a, b, ex, ey, nx, ny, both=False, dashed=False, label=""):
    E.append(dict(a=a, b=b, ex=ex, ey=ey, nx=nx, ny=ny, both=both, dashed=dashed, label=label))


def fy(center, top=90, h=690):
    return round((center - top) / h, 4)


edge("u1", "w1", 1, .5, 0, .5, label="câu hỏi, mua vé")
edge("u3", "w2", 1, .3, 0, .5, dashed=True, label="quét QR")
edge("u3", "w3", 1, .7, 0, .5, dashed=True, label="quản trị")
edge("w1", "gw", 1, .5, 0, fy(185), both=True)
edge("w2", "gw", 1, .5, 0, fy(435), both=True, dashed=True)
edge("w3", "gw", 1, .5, 0, fy(685), both=True, dashed=True)
edge("gw", "s1", 1, fy(200), 0, .5, both=True)
edge("gw", "s2", 1, fy(390), 0, .5, both=True, dashed=True)
edge("gw", "s3", 1, fy(525), 0, .5, both=True, dashed=True)
edge("gw", "s4", 1, fy(695), 0, .5, both=True)
edge("s1", "d1", 1, .5, 0, .5, both=True)
edge("s2", "d2", 1, .5, 0, .5, dashed=True)
edge("d2", "d1", .5, 0, .5, 1)
edge("s3", "d3", 1, .5, 0, .5, both=True, dashed=True)
edge("src", "d2", 0, .5, 1, .5)
for cx, ext_id in ((365, "e1"), (785, "e3"), (1205, "e5")):
    fx = round((cx - 260) / 1030, 4)
    edge("sys", "ch", fx, 1, fx, 0, both=True)
for k, (i, *_r) in enumerate(ext):
    c = 270 + k * 210 + 95
    fx = round((c - 260) / 1030, 4)
    edge("ch", i, fx, 1, .5, 0, both=True, dashed=ext[k][3])

BYID = {b["id"]: b for b in B}


# ======================= draw.io XML =======================
def html_label(b):
    parts = []
    if b["title"]:
        parts.append("<b>%s</b>" % escape(b["title"]))
    if b["body"]:
        parts.append(escape(b["body"]).replace("\n", "<br>"))
    return "<br>".join(parts)


def style_for(b):
    k = b["kind"]
    dash = "dashed=1;dashPattern=6 4;" if b["dashed"] else ""
    base = f"html=1;whiteSpace=wrap;fillColor={b['fill']};strokeColor={b['stroke']};fontSize=12;{dash}"
    if k == "boundary":
        return base + "rounded=1;arcSize=2;strokeWidth=2;dashed=1;dashPattern=8 6;fillColor=#fafafa;"
    if k == "vertical":
        return base + "rounded=1;arcSize=12;horizontal=0;fontSize=14;"
    if k == "actor":
        return ("shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;"
                "outlineConnect=0;fontSize=12;strokeColor=#333333;fillColor=#ffffff;")
    if k == "text":
        return "text;html=1;align=left;verticalAlign=middle;fontSize=14;fontStyle=1;"
    if k == "sub":
        return base + "rounded=1;arcSize=10;verticalAlign=middle;"
    if k == "channel":
        return base + "rounded=1;arcSize=30;verticalAlign=middle;"
    return base + "rounded=1;arcSize=6;verticalAlign=top;spacingTop=4;"


def emit_xml():
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    for b in B:
        val = html_label(b)
        if b["kind"] == "boundary":
            val = ""
        geom = f'<mxGeometry x="{b["x"]}" y="{b["y"]}" width="{b["w"]}" height="{b["h"]}" as="geometry"/>'
        cells.append(f'<mxCell id="{b["id"]}" value="{escape(val, {chr(34): "&quot;"})}" '
                     f'style="{style_for(b)}" vertex="1" parent="1">{geom}</mxCell>')
    # nhãn "Museum Guide System"
    cells.append('<mxCell id="systitle" value="&lt;b&gt;Museum Guide System&lt;/b&gt;" '
                 'style="text;html=1;align=right;verticalAlign=middle;fontSize=14;" vertex="1" parent="1">'
                 '<mxGeometry x="1040" y="760" width="240" height="24" as="geometry"/></mxCell>')
    for n, (bid, num) in enumerate(BADGES):
        b = BYID[bid]
        bx, by = b["x"] - 10, b["y"] - 10
        if b["kind"] == "actor":
            bx, by = b["x"] - 8, b["y"] - 4
        if b["kind"] == "text":
            bx, by = b["x"] - 4, b["y"] + 7
        cells.append(f'<mxCell id="badge{n}" value="{num}" style="ellipse;html=1;fillColor=#111111;'
                     f'fontColor=#ffffff;strokeColor=none;fontSize=11;fontStyle=1;" vertex="1" parent="1">'
                     f'<mxGeometry x="{bx}" y="{by}" width="24" height="24" as="geometry"/></mxCell>')
    for n, e in enumerate(E):
        dash = "dashed=1;dashPattern=6 4;" if e["dashed"] else ""
        start = "startArrow=classic;startFill=1;" if e["both"] else "startArrow=none;"
        st = (f"edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;endArrow=classic;endFill=1;{start}{dash}"
              f"strokeWidth=1.6;exitX={e['ex']};exitY={e['ey']};exitDx=0;exitDy=0;"
              f"entryX={e['nx']};entryY={e['ny']};entryDx=0;entryDy=0;fontSize=11;labelBackgroundColor=#ffffff;")
        cells.append(f'<mxCell id="e{n}" value="{escape(e["label"])}" style="{st}" edge="1" parent="1" '
                     f'source="{e["a"]}" target="{e["b"]}"><mxGeometry relative="1" as="geometry"/></mxCell>')
    # chú giải
    cells.append('<mxCell id="lg1" value="Đã xây dựng" style="rounded=1;html=1;fillColor=#ffffff;strokeColor=#333333;'
                 'fontSize=11;" vertex="1" parent="1"><mxGeometry x="30" y="1075" width="110" height="26" as="geometry"/></mxCell>')
    cells.append('<mxCell id="lg2" value="Dự kiến" style="rounded=1;html=1;fillColor=#ffffff;strokeColor=#333333;'
                 'dashed=1;dashPattern=6 4;fontSize=11;" vertex="1" parent="1"><mxGeometry x="150" y="1075" width="110" height="26" as="geometry"/></mxCell>')
    cells.append('<mxCell id="cap" value="&lt;b&gt;Hình 1.&lt;/b&gt; Tổng quan hệ thống mức cao – Museum Guide" '
                 'style="text;html=1;align=center;verticalAlign=middle;fontSize=15;" vertex="1" parent="1">'
                 '<mxGeometry x="420" y="1070" width="700" height="30" as="geometry"/></mxCell>')
    return ('<mxfile host="app.diagrams.net"><diagram name="High-level overview" id="hlo">'
            '<mxGraphModel dx="1500" dy="1100" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" '
            'arrows="1" fold="1" page="1" pageScale="1" pageWidth="1560" pageHeight="1130" math="0" shadow="0">'
            '<root>' + "".join(cells) + '</root></mxGraphModel></diagram></mxfile>')


open(f"{OUT}/hlo.drawio", "w", encoding="utf-8").write(emit_xml())

# ======================= PNG xem trước (PIL) =======================
from PIL import Image, ImageDraw, ImageFont

S = 1.5
W, H = int(1560 * S), int(1130 * S)
img = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(img)
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
f = lambda sz, bold=False: ImageFont.truetype(FB if bold else FR, int(sz * S))


def sc(v):
    return int(v * S)


def dashed_rect(x0, y0, x1, y1, col, w, dash=9, gap=6):
    for (ax, ay, bx, by) in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
        dashed_line(ax, ay, bx, by, col, w, dash, gap)


def dashed_line(x0, y0, x1, y1, col, w, dash=9, gap=6):
    import math
    L = math.hypot(x1 - x0, y1 - y0)
    if L == 0:
        return
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    t = 0
    while t < L:
        e = min(t + dash, L)
        d.line([(x0 + ux * t, y0 + uy * t), (x0 + ux * e, y0 + uy * e)], fill=col, width=w)
        t += dash + gap


def center_text(cx, cy, lines, fonts, col="#111"):
    hs = [fo.getbbox("Ag")[3] + 3 for fo in fonts]
    tot = sum(hs)
    y = cy - tot / 2
    for ln, fo, h in zip(lines, fonts, hs):
        wd = d.textlength(ln, font=fo)
        d.text((cx - wd / 2, y), ln, font=fo, fill=col)
        y += h


for b in B:
    x, y, w, h = sc(b["x"]), sc(b["y"]), sc(b["w"]), sc(b["h"])
    k = b["kind"]
    if k == "actor":
        cx = x + w // 2
        d.ellipse([cx - sc(9), y, cx + sc(9), y + sc(18)], outline="#333", width=2)
        d.line([cx, y + sc(18), cx, y + sc(48)], fill="#333", width=2)
        d.line([cx - sc(16), y + sc(28), cx + sc(16), y + sc(28)], fill="#333", width=2)
        d.line([cx, y + sc(48), cx - sc(14), y + sc(72)], fill="#333", width=2)
        d.line([cx, y + sc(48), cx + sc(14), y + sc(72)], fill="#333", width=2)
        lines = [b["title"]] + ([b["body"]] if b["body"] else [])
        for j, ln in enumerate(lines):
            wd = d.textlength(ln, font=f(12, j == 0))
            d.text((cx - wd / 2, y + sc(80) + j * sc(16)), ln, font=f(12, j == 0), fill="#111")
        continue
    if k == "text":
        d.text((x, y + sc(8)), b["body"], font=f(14, True), fill="#111")
        continue
    r = sc(10) if k != "boundary" else sc(6)
    if k == "boundary":
        d.rounded_rectangle([x, y, x + w, y + h], radius=r, fill=b["fill"])
        dashed_rect(x, y, x + w, y + h, "#333", 3, 14, 9)
        continue
    d.rounded_rectangle([x, y, x + w, y + h], radius=r, fill=b["fill"],
                        outline=None if b["dashed"] else b["stroke"], width=2)
    if b["dashed"]:
        dashed_rect(x, y, x + w, y + h, b["stroke"], 2)
    if k == "vertical":
        txt = b["title"]
        fo = f(14, True)
        tw = int(d.textlength(txt, font=fo)) + 10
        tmp = Image.new("RGBA", (tw, sc(24)), (0, 0, 0, 0))
        ImageDraw.Draw(tmp).text((5, 0), txt, font=fo, fill="#111")
        tmp = tmp.rotate(90, expand=True)
        img.paste(tmp, (x + w // 2 - tmp.width // 2, y + h // 2 - tmp.height // 2), tmp)
        continue
    bl = b["body"].split("\n") if b["body"] else []
    if k in ("sub", "channel"):
        lines = ([b["title"]] if b["title"] else []) + bl
        center_text(x + w / 2, y + h / 2, lines, [f(11.5, bool(b["title"]) and i == 0) for i in range(len(lines))])
    elif k == "group":
        center_text(x + w / 2, y + sc(18), [b["title"]], [f(12, True)])
    else:
        wd = d.textlength(b["title"], font=f(12.5, True))
        d.text((x + (w - wd) / 2, y + sc(6)), b["title"], font=f(12.5, True), fill="#111")
        if bl:
            top = y + sc(6) + sc(18)
            avail = h - sc(26)
            center_text(x + w / 2, top + avail / 2, bl, [f(11.5)] * len(bl))


def pt(bid, fx, fy_):
    b = BYID[bid]
    return b["x"] + fx * b["w"], b["y"] + fy_ * b["h"]


def arrowhead(x, y, ux, uy, col):
    s = 9 * S
    px, py = -uy, ux
    d.polygon([(x, y), (x - ux * s + px * s * .45, y - uy * s + py * s * .45),
               (x - ux * s - px * s * .45, y - uy * s - py * s * .45)], fill=col)


for e in E:
    x0, y0 = pt(e["a"], e["ex"], e["ey"])
    x1, y1 = pt(e["b"], e["nx"], e["ny"])
    X0, Y0, X1, Y1 = sc(x0), sc(y0), sc(x1), sc(y1)
    # đường: thẳng nếu cùng y hoặc cùng x, ngược lại gấp khúc ngang-dọc-ngang
    if abs(Y0 - Y1) < 2 or abs(X0 - X1) < 2:
        segs = [(X0, Y0, X1, Y1)]
    else:
        mx = (X0 + X1) // 2
        segs = [(X0, Y0, mx, Y0), (mx, Y0, mx, Y1), (mx, Y1, X1, Y1)]
    for s_ in segs:
        if e["dashed"]:
            dashed_line(*s_, "#222", 3, 10, 6)
        else:
            d.line(s_, fill="#222", width=3)
    sx, sy, ex_, ey_ = segs[-1]
    import math
    L = math.hypot(ex_ - sx, ey_ - sy) or 1
    arrowhead(ex_, ey_, (ex_ - sx) / L, (ey_ - sy) / L, "#222")
    if e["both"]:
        sx, sy, ex_, ey_ = segs[0]
        L = math.hypot(ex_ - sx, ey_ - sy) or 1
        arrowhead(sx, sy, (sx - ex_) / L, (sy - ey_) / L, "#222")
    if e["label"]:
        mx, my = (X0 + X1) / 2, (Y0 + Y1) / 2
        fo = f(10.5)
        wd = d.textlength(e["label"], font=fo)
        d.rectangle([mx - wd / 2 - 3, my - sc(18), mx + wd / 2 + 3, my - sc(3)], fill="white")
        d.text((mx - wd / 2, my - sc(18)), e["label"], font=fo, fill="#111")

# nhãn khung + badges + chú giải
tt = "Museum Guide System"
d.text((sc(1280) - d.textlength(tt, font=f(14, True)), sc(762)), tt, font=f(14, True), fill="#111")
for bid, num in BADGES:
    b = BYID[bid]
    bx, by = b["x"] - 10, b["y"] - 10
    if b["kind"] == "actor":
        bx, by = b["x"] - 8, b["y"] - 4
    if b["kind"] == "text":
        bx, by = b["x"] - 4, b["y"] + 7
    d.ellipse([sc(bx), sc(by), sc(bx + 24), sc(by + 24)], fill="#111")
    wd = d.textlength(num, font=f(11, True))
    d.text((sc(bx + 12) - wd / 2, sc(by + 12) - sc(7)), num, font=f(11, True), fill="white")
d.rounded_rectangle([sc(30), sc(1075), sc(140), sc(1101)], radius=sc(6), outline="#333", width=2)
d.text((sc(42), sc(1081)), "Đã xây dựng", font=f(11), fill="#111")
dashed_rect(sc(150), sc(1075), sc(260), sc(1101), "#333", 2)
d.text((sc(176), sc(1081)), "Dự kiến", font=f(11), fill="#111")
cap1, cap2 = "Hình 1. ", "Tổng quan hệ thống mức cao – Museum Guide"
x0 = sc(770) - (d.textlength(cap1, font=f(15, True)) + d.textlength(cap2, font=f(15))) / 2
d.text((x0, sc(1076)), cap1, font=f(15, True), fill="#111")
d.text((x0 + d.textlength(cap1, font=f(15, True)), sc(1076)), cap2, font=f(15), fill="#111")
img.save(f"{OUT}/hlo_preview.png")
print("ok", len(B), "boxes", len(E), "edges")
