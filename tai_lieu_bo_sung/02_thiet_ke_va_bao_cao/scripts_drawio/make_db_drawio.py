"""Sinh file .drawio minh hoạ slide "Thiết kế cơ sở dữ liệu" (toàn bộ là shape draw.io, sửa được)."""
import base64
from html import escape
from PIL import ImageFont

FONT_B = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 21)
NAVY, GOLD, INK = "#2F2C7C", "#F5B921", "#1D1B4D"

cells = []
_id = [10]


def nid(prefix="c"):
    _id[0] += 1
    return f"{prefix}{_id[0]}"


def vertex(value, style, x, y, w, h, parent="1", cid=None):
    cid = cid or nid()
    cells.append(f'<mxCell id="{cid}" value="{escape(value, quote=True)}" style="{style}" vertex="1" parent="{parent}">'
                 f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    return cid


def edge(src, dst, style, cid=None):
    cid = cid or nid("e")
    cells.append(f'<mxCell id="{cid}" style="{style}" edge="1" parent="1" source="{src}" target="{dst}">'
                 f'<mxGeometry relative="1" as="geometry"/></mxCell>')
    return cid


def svg_img(svg):
    return "data:image/svg+xml," + base64.b64encode(svg.encode()).decode()


LINE = f"endArrow=none;html=1;strokeColor={NAVY};strokeWidth=3;rounded=1;"

# ---------------- Công nghệ: SQLite + JSON ----------------
sqlite = vertex("", f"shape=cylinder3;whiteSpace=wrap;html=1;boundedLbl=1;backgroundOutline=1;size=18;"
                    f"fillColor=#E9E8FB;strokeColor={NAVY};strokeWidth=4;", 240, 20, 120, 135, cid="sqlite")
# vòng ngăn ở thân trụ cho giống biểu tượng cơ sở dữ liệu
for k, yy in enumerate((62, 100)):
    vertex("", f"shape=mxgraph.basic.arc;html=1;startAngle=0.25;endAngle=0.75;strokeWidth=4;strokeColor={NAVY};fillColor=none;",
           240, 20 + yy - 18, 120, 36, cid=f"ring{k}")
vertex("", f"ellipse;html=1;fillColor={GOLD};strokeColor=none;", 270, 30, 60, 16, cid="sqlite_top")
sqlite_lbl = vertex(f'<b style="font-size:32px;color:{NAVY}">SQLite</b><br><span style="font-size:19px;color:#555A7A">bảng dữ liệu, quan hệ</span>',
                    "text;html=1;align=center;verticalAlign=top;whiteSpace=wrap;", 175, 160, 250, 80, cid="sqlite_lbl")

vertex("+", f"ellipse;html=1;fillColor={GOLD};strokeColor=none;fontSize=44;fontStyle=1;fontColor={NAVY};"
            "verticalAlign=middle;spacingBottom=4;", 470, 62, 60, 60, cid="plus")

json = vertex("{ }", f"shape=note;whiteSpace=wrap;html=1;backgroundOutline=1;size=30;fillColor=#FFF7DC;strokeColor={NAVY};"
                     f"strokeWidth=4;fontFamily=Courier New;fontSize=44;fontStyle=1;fontColor={NAVY};verticalAlign=middle;spacingTop=14;",
              645, 20, 110, 135, cid="json")
json_lbl = vertex(f'<b style="font-size:32px;color:{NAVY}">JSON</b><br><span style="font-size:19px;color:#555A7A">nội dung có cấu trúc</span>',
                  "text;html=1;align=center;verticalAlign=top;whiteSpace=wrap;", 575, 160, 250, 80, cid="json_lbl")

hub = vertex("Lưu trữ &amp; tổ chức dữ liệu", f"rounded=1;arcSize=50;whiteSpace=wrap;html=1;fillColor={NAVY};strokeColor=none;"
                                              "fontColor=#FFFFFF;fontSize=27;fontStyle=1;shadow=1;", 250, 292, 500, 64, cid="hub")
EDGE_IN = LINE + "edgeStyle=orthogonalEdgeStyle;exitX=0.5;exitY=1;exitDx=0;exitDy=0;entryX=0.5;entryY=0;entryDx=0;entryDy=0;"
edge(sqlite_lbl, hub, EDGE_IN, cid="e_sqlite")
edge(json_lbl, hub, EDGE_IN, cid="e_json")

# ---------------- 4 nhóm dữ liệu ----------------
ICONS = {
    "museum": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" fill="{c}"><path d="M16 3 2 11v3h28v-3z"/><rect x="5" y="16" width="4" height="9"/><rect x="14" y="16" width="4" height="9"/><rect x="23" y="16" width="4" height="9"/><rect x="2" y="26" width="28" height="4"/></svg>',
    "book": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" fill="none" stroke="{c}" stroke-width="3" stroke-linejoin="round"><path d="M16 8C12 5 7 5 3 6v19c4-1 9-1 13 2 4-3 9-3 13-2V6c-4-1-9-1-13 2zM16 8v19"/></svg>',
    "chat": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" fill="{c}"><path d="M5 5h22a3 3 0 0 1 3 3v12a3 3 0 0 1-3 3H14l-7 6v-6H5a3 3 0 0 1-3-3V8a3 3 0 0 1 3-3z"/><g fill="#fff"><circle cx="10" cy="14" r="2"/><circle cx="16" cy="14" r="2"/><circle cx="22" cy="14" r="2"/></g></svg>',
    "ticket": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" fill="{c}"><path d="M3 8h26v5a3 3 0 0 0 0 6v5H3v-5a3 3 0 0 0 0-6z"/><path d="M20 9v14" stroke="#fff" stroke-width="2" stroke-dasharray="3 3"/></svg>',
}
GROUPS = [
    ("g_museum", "Dữ liệu bảo tàng", "museum", NAVY, "#EEEDFB", ["Khu vực", "Chủ đề", "Hiện vật", "Sự kiện lịch sử"], 20, 398, False),
    ("g_kb", "Kho tri thức", "book", "#0E7C86", "#E4F5F6", ["Tài liệu", "Hình ảnh", "Nội dung", "Nguồn tham khảo"], 525, 398, False),
    ("g_chat", "Dữ liệu hội thoại", "chat", "#C2410C", "#FDEEE4", ["Phiên trò chuyện", "Lịch sử hỏi đáp"], 20, 690, False),
    ("g_ext", "Dữ liệu mở rộng", "ticket", "#6D4BC9", "#F0EBFC", ["Tài khoản", "Loại vé", "Đơn đặt vé", "Vé điện tử"], 525, 690, True),
]
CW, CH, HEAD = 455, 262, 76
for gid, title, icon, col, bg, chips, x, y, ext in GROUPS:
    vertex(title, f"swimlane;html=1;startSize={HEAD};rounded=1;absoluteArcSize=1;arcSize=40;collapsible=0;"
                  f"fillColor={col};swimlaneFillColor=#FFFFFF;strokeColor={col};strokeWidth=3;swimlaneLine=0;"
                  f"fontColor=#FFFFFF;fontSize=29;fontStyle=1;align=left;spacingLeft=74;shadow=1;"
                  + ("dashed=1;dashPattern=8 4;" if ext else ""), x, y, CW, CH, cid=gid)
    vertex("", "ellipse;html=1;fillColor=#FFFFFF;strokeColor=none;", 16, 12, 52, 52, parent=gid)
    vertex("", f"shape=image;html=1;imageAspect=1;aspect=fixed;image={svg_img(ICONS[icon].format(c=col))};",
           26, 22, 32, 32, parent=gid)
    # các ô dữ liệu, tự xuống dòng theo chiều rộng thẻ
    cx, cy, PAD, GAP, H = 16, HEAD + 20, 16, 12, 48
    for name in chips:
        w = int(FONT_B.getlength(name)) + 34
        if cx + w > CW - PAD:
            cx, cy = 16, cy + H + 14
        vertex(name, f"rounded=1;arcSize=24;whiteSpace=wrap;html=1;fillColor={bg};strokeColor={col};strokeWidth=1.5;"
                     f"fontColor={INK};fontSize=21;fontStyle=1;", cx, cy, w, H, parent=gid)
        cx += w + GAP

# trục nối: hub → 2 điểm nối → 4 thẻ
DOT = f"ellipse;html=1;fillColor={GOLD};strokeColor={NAVY};strokeWidth=3;"
j1 = vertex("", DOT, 492, 398 + CH / 2 - 8, 16, 16, cid="j1")
j2 = vertex("", DOT, 492, 690 + CH / 2 - 8, 16, 16, cid="j2")
edge(hub, j1, LINE + "exitX=0.5;exitY=1;exitDx=0;exitDy=0;entryX=0.5;entryY=0;entryDx=0;entryDy=0;", cid="e_spine1")
edge(j1, j2, LINE + "exitX=0.5;exitY=1;exitDx=0;exitDy=0;entryX=0.5;entryY=0;entryDx=0;entryDy=0;", cid="e_spine2")
for j, left, right in ((j1, "g_museum", "g_kb"), (j2, "g_chat", "g_ext")):
    edge(j, left, LINE + "exitX=0;exitY=0.5;exitDx=0;exitDy=0;entryX=1;entryY=0.5;entryDx=0;entryDy=0;")
    edge(j, right, LINE + "exitX=1;exitY=0.5;exitDx=0;exitDy=0;entryX=0;entryY=0.5;entryDx=0;entryDy=0;")

xml = ('<mxfile host="app.diagrams.net"><diagram name="Thiết kế cơ sở dữ liệu" id="csdl">'
       '<mxGraphModel dx="1000" dy="1000" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" '
       'page="1" pageScale="1" pageWidth="1000" pageHeight="980" math="0" shadow="0" background="#FFFFFF"><root>'
       '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>")
open("/home/claude/out/thiet-ke-csdl.drawio", "w", encoding="utf-8").write(xml)
print("ok", len(cells), "cells")
