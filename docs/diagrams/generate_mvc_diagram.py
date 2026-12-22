#!/usr/bin/env python3
"""Tạo sơ đồ kiến trúc MVC (theo chuẩn Web MVC của Ian Sommerville) ở cả 2 định dạng:
- docs/diagrams/mvc_architecture.png (PNG 300 DPI cho báo cáo/slide)
- docs/diagrams/mvc_architecture.drawio (file Draw.io XML chỉnh sửa được)
"""
from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(__file__).resolve().parent
OUT_PNG = OUT_DIR / "mvc_architecture.png"
OUT_DRAWIO = OUT_DIR / "mvc_architecture.drawio"

FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def draw_arrow(
    draw: ImageDraw.ImageDraw,
    p1: tuple[float, float],
    p2: tuple[float, float],
    color: str = "#1E293B",
    width: int = 4,
    head: int = 16,
) -> None:
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    if length < 1:
        return
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    ex, ey = x2 - ux * head, y2 - uy * head
    draw.line([(x1, y1), (ex, ey)], fill=color, width=width)
    draw.polygon(
        [
            (x2, y2),
            (ex + px * head * 0.52, ey + py * head * 0.52),
            (ex - px * head * 0.52, ey - py * head * 0.52),
        ],
        fill=color,
    )


def draw_ortho_arrow(
    draw: ImageDraw.ImageDraw,
    points: list[tuple[float, float]],
    color: str = "#1E293B",
    width: int = 4,
    head: int = 16,
) -> None:
    for a, b in zip(points[:-2], points[1:-1]):
        draw.line([a, b], fill=color, width=width)
    draw_arrow(draw, points[-2], points[-1], color=color, width=width, head=head)


def draw_multiline_centered(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    lines: list[tuple[str, ImageFont.FreeTypeFont, str]],
    gap: int = 6,
    bg_pill: bool = False,
) -> None:
    dims = []
    for text, fnt, _ in lines:
        bb = draw.textbbox((0, 0), text, font=fnt)
        dims.append((bb[2] - bb[0], bb[3] - bb[1]))
    total_h = sum(h for _, h in dims) + gap * (len(lines) - 1)
    max_w = max(w for w, _ in dims)
    if bg_pill:
        pad_x, pad_y = 14, 8
        draw.rounded_rectangle(
            [cx - max_w / 2 - pad_x, cy - total_h / 2 - pad_y, cx + max_w / 2 + pad_x, cy + total_h / 2 + pad_y],
            radius=10,
            fill="#FFFFFF",
            outline="#CBD5E1",
            width=2,
        )
    y = cy - total_h / 2
    for (text, fnt, color), (w, h) in zip(lines, dims):
        draw.text((cx - w / 2, y), text, font=fnt, fill=color)
        y += h + gap


def draw_mvc_box(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    title: str,
    subtitle: str,
    bullets: list[str],
    header_fill: str,
    border_color: str,
    header_h: int = 86,
) -> None:
    x0, y0, x1, y1 = box
    # Shadow
    draw.rounded_rectangle([x0 + 6, y0 + 8, x1 + 6, y1 + 8], radius=16, fill="#E2E8F0")
    # Body
    draw.rounded_rectangle([x0, y0, x1, y1], radius=16, fill="#FFFFFF", outline=border_color, width=4)
    # Header bar (top rounded + bottom flat)
    draw.rounded_rectangle([x0, y0, x1, y0 + header_h], radius=16, fill=header_fill, outline=border_color, width=4)
    draw.rectangle([x0 + 4, y0 + header_h - 16, x1 - 4, y0 + header_h], fill=header_fill)
    draw.line([(x0, y0 + header_h), (x1, y0 + header_h)], fill=border_color, width=3)

    # Header text
    draw_multiline_centered(
        draw,
        (x0 + x1) / 2,
        y0 + header_h / 2,
        [
            (title, font(27, bold=True), "#0F172A"),
            (subtitle, font(18), "#1E3A8A"),
        ],
        gap=4,
    )

    # Bullet list
    f_item = font(20)
    y = y0 + header_h + 22
    for line in bullets:
        is_bold = line.startswith("**") and line.endswith("**")
        txt = line.strip("*") if is_bold else line
        fnt = font(20, bold=True) if is_bold else f_item
        col = "#0F172A" if is_bold else "#1E293B"
        draw.text((x0 + 26, y), txt, font=fnt, fill=col)
        bb = draw.textbbox((0, 0), txt, font=fnt)
        y += (bb[3] - bb[1]) + 14


def generate_png() -> None:
    W, H = 2200, 1460
    img = Image.new("RGBA", (W, H), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    # ---- Header ----
    draw_multiline_centered(
        draw,
        W / 2,
        78,
        [
            ("KIẾN TRÚC ỨNG DỤNG WEB THEO MÔ HÌNH MVC", font(42, bold=True), "#0F172A"),
            ("Dự án Vĩ tuyến 17 · Di sản số (Ánh xạ theo chuẩn Web MVC — Ian Sommerville)", font(23), "#475569"),
        ],
        gap=10,
    )
    draw.line([(100, 142), (W - 100, 142)], fill="#CBD5E1", width=3)

    # ---- Top Oval: Browser ----
    ov_w, ov_h = 680, 126
    ov_x0, ov_y0 = (W - ov_w) // 2, 182
    ov_x1, ov_y1 = ov_x0 + ov_w, ov_y0 + ov_h
    draw.ellipse([ov_x0 + 5, ov_y0 + 7, ov_x1 + 5, ov_y1 + 7], fill="#E2E8F0")
    draw.ellipse([ov_x0, ov_y0, ov_x1, ov_y1], fill="#F0F9FF", outline="#0284C7", width=4)
    draw_multiline_centered(
        draw,
        W / 2,
        (ov_y0 + ov_y1) / 2,
        [
            ("Browser (Khách tham quan / Quản trị viên)", font(25, bold=True), "#0F172A"),
            ("HTTPS (Caddy) → Nginx → React SPA & /mg/api/*", font(19), "#0369A1"),
        ],
        gap=6,
    )

    # ---- Controller Box (Left) ----
    ctrl_box = (110, 420, 870, 820)
    draw_mvc_box(
        draw,
        ctrl_box,
        title="Controller",
        subtitle="FastAPI API Layer (museum-guide/backend/app/api/)",
        bullets=[
            "• Tiếp nhận HTTP Request & phân quyền phiên (deps.py, security.py)",
            "• Kiểm định dữ liệu đầu vào bằng Pydantic schemas",
            "• Điều phối nghiệp vụ tài khoản, vé & quản trị:",
            "   accounts.py · tickets.py · visitor_workspace.py · admin_operations.py",
            "• Điều phối nội dung, thuyết minh & trợ lý AI:",
            "   chat.py · narration.py · story.py · topics.py · images.py · editorial.py",
        ],
        header_fill="#7DD3FC",
        border_color="#0284C7",
    )

    # ---- View Box (Right) ----
    view_box = (1330, 420, 2090, 820)
    draw_mvc_box(
        draw,
        view_box,
        title="View",
        subtitle="React + TypeScript SPA (frontend/src/)",
        bullets=[
            "• Hiển thị giao diện động theo trạng thái & đa ngôn ngữ (VI/EN/ZH)",
            "• Bản đồ 6 khu di tích & Nhà trưng bày 4 gian:",
            "   Museum.tsx · Zones.tsx · MapCamera.tsx · ZoneLayout.tsx",
            "• Trợ lý AI streaming & trình phát thuyết minh:",
            "   Assistant.tsx · ChatDock.tsx · Narration.tsx · IntroVideoPlayer.tsx",
            "• Cổng vé, QR Camera, Hồ sơ & Quản trị:",
            "   VisitPortal.tsx · QrCamera.tsx · AdminWorkspace.tsx · AuthView.tsx",
        ],
        header_fill="#7DD3FC",
        border_color="#0284C7",
    )

    # ---- Model Box (Bottom Center) ----
    model_box = (520, 1005, 1680, 1385)
    draw_mvc_box(
        draw,
        model_box,
        title="Model",
        subtitle="Business Logic, AI/RAG Services & Databases (app/services/ & app/database/)",
        bullets=[
            "• Xử lý nghiệp vụ & AI: rag_service.py · retrieval_service.py · llm_service.py (Groq/Gemini)",
            "   tts_service.py (TinyVoca/Piper) · visit_wallet.py · live_events.py (SSE)",
            "• SQLite + Vector Index: museum-guide.db (1.007 đoạn tư liệu, 87 ảnh), NumPy E5",
            "• PostgreSQL 17 (visitor_models.py, SQLAlchemy):",
            "   accounts · tickets · ticket_items · visits · journeys · admin_audit_logs",
        ],
        header_fill="#7DD3FC",
        border_color="#0284C7",
    )

    # ---- Arrows (following Sommerville's Web MVC pattern) ----
    # 1. Browser -> Controller
    draw_arrow(draw, (ov_x0 + 130, ov_y1 - 8), (ctrl_box[0] + 430, ctrl_box[1] - 6), color="#0F172A", width=4)
    draw_multiline_centered(
        draw,
        565,
        322,
        [
            ("HTTP Request", font(20, bold=True), "#0F172A"),
            ("REST / API (/mg/api/*)", font(17), "#475569"),
        ],
        gap=7,
        bg_pill=True,
    )

    # 2. View -> Browser
    draw_arrow(draw, (view_box[0] + 330, view_box[1] - 6), (ov_x1 - 130, ov_y1 - 8), color="#0F172A", width=4)
    draw_multiline_centered(
        draw,
        1635,
        322,
        [
            ("Render UI / Audio / SSE", font(20, bold=True), "#0F172A"),
            ("Hiển thị lên trình duyệt", font(17), "#475569"),
        ],
        gap=7,
        bg_pill=True,
    )

    # 3. Controller -> View (View selection / JSON response)
    y_c2v = 560
    draw_arrow(draw, (ctrl_box[2] + 6, y_c2v), (view_box[0] - 6, y_c2v), color="#0369A1", width=4)
    draw_multiline_centered(
        draw,
        (ctrl_box[2] + view_box[0]) / 2,
        y_c2v - 44,
        [
            ("JSON Response / View State", font(19, bold=True), "#0369A1"),
            ("(Form to display / Route)", font(16), "#475569"),
        ],
        gap=8,
    )

    # 4. View -> Controller (User events)
    y_v2c = 685
    draw_arrow(draw, (view_box[0] - 6, y_v2c), (ctrl_box[2] + 6, y_v2c), color="#0F172A", width=4)
    draw_multiline_centered(
        draw,
        (ctrl_box[2] + view_box[0]) / 2,
        y_v2c + 44,
        [
            ("User Events", font(19, bold=True), "#0F172A"),
            ("(Đặt vé, quét QR, hỏi AI, quản trị)", font(16), "#475569"),
        ],
        gap=8,
    )

    # 5. Controller -> Model (Update request)
    draw_ortho_arrow(
        draw,
        [(ctrl_box[0] + 240, ctrl_box[3] + 4), (ctrl_box[0] + 240, 1205), (model_box[0] - 6, 1205)],
        color="#0F172A",
        width=4,
    )
    draw_multiline_centered(
        draw,
        245,
        1020,
        [
            ("Update request", font(20, bold=True), "#0F172A"),
            ("Ghi đơn vé, trừ lượt,", font(17), "#475569"),
            ("lưu chat & nhật ký", font(17), "#475569"),
        ],
        gap=4,
        bg_pill=True,
    )

    # 6. Model -> View (Change notification — SSE)
    draw_arrow(draw, (1470, model_box[1] - 6), (1470, view_box[3] + 6), color="#047857", width=4)
    draw_multiline_centered(
        draw,
        1295,
        915,
        [
            ("Change notification", font(19, bold=True), "#047857"),
            ("SSE: /chat/stream,", font(17), "#065F46"),
            ("/account/events", font(17), "#065F46"),
        ],
        gap=3,
        bg_pill=True,
    )

    # 7. View -> Model (State / Refresh query)
    draw_ortho_arrow(
        draw,
        [(1820, view_box[3] + 4), (1820, 1205), (model_box[2] + 6, 1205)],
        color="#0F172A",
        width=4,
    )
    draw_multiline_centered(
        draw,
        1955,
        1020,
        [
            ("Refresh / State query", font(20, bold=True), "#0F172A"),
            ("GET zones, images,", font(17), "#475569"),
            ("access & audio cache", font(17), "#475569"),
        ],
        gap=4,
        bg_pill=True,
    )

    # Footer
    draw.text(
        (110, H - 40),
        "Nguồn: Kiến trúc dự án Vĩ tuyến 17 · Di sản số (frontend/src + museum-guide/backend/app) — docs/diagrams/mvc_architecture.drawio",
        font=font(16),
        fill="#64748B",
    )

    img.convert("RGB").save(OUT_PNG, format="PNG", dpi=(300, 300))
    print(f"Saved MVC PNG to {OUT_PNG} ({W}x{H}px)")


def generate_drawio() -> None:
    """Xuất file XML chuẩn Draw.io (mxfile) mở trực tiếp trên app.diagrams.net / VS Code."""
    xml = """<mxfile host="app.diagrams.net" modified="2026-12-21T10:22:00.000Z" agent="draw.io" version="24.7.17" type="device">
  <diagram id="mvc-vituyen17" name="Kiến trúc MVC - Vĩ tuyến 17">
    <mxGraphModel dx="1420" dy="880" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="1600" pageHeight="1050" math="0" shadow="0">
      <root>
        <mxCell id="0" />
        <mxCell id="1" parent="0" />

        <!-- Title -->
        <mxCell id="title" value="&lt;b style=&quot;font-size:22px;&quot;&gt;KIẾN TRÚC ỨNG DỤNG WEB THEO MÔ HÌNH MVC&lt;/b&gt;&lt;br&gt;&lt;font color=&quot;#475569&quot; style=&quot;font-size:13px;&quot;&gt;Dự án Vĩ tuyến 17 · Di sản số (Ánh xạ theo chuẩn Web MVC — Ian Sommerville)&lt;/font&gt;" style="text;html=1;align=center;verticalAlign=middle;whiteSpace=wrap;rounded=0;fontFamily=Helvetica;fontColor=#0F172A;" vertex="1" parent="1">
          <mxGeometry x="300" y="20" width="1000" height="65" as="geometry" />
        </mxCell>

        <!-- Browser (Oval) -->
        <mxCell id="browser" value="&lt;b style=&quot;font-size:15px;&quot;&gt;Browser (Khách tham quan / Quản trị viên)&lt;/b&gt;&lt;br&gt;&lt;font color=&quot;#0369A1&quot; style=&quot;font-size:12px;&quot;&gt;HTTPS (Caddy) → Nginx → React SPA &amp;amp; /mg/api/*&lt;/font&gt;" style="ellipse;whiteSpace=wrap;html=1;fillColor=#F0F9FF;strokeColor=#0284C7;strokeWidth=2.5;fontColor=#0F172A;shadow=1;" vertex="1" parent="1">
          <mxGeometry x="550" y="110" width="500" height="86" as="geometry" />
        </mxCell>

        <!-- Controller (Swimlane) -->
        <mxCell id="controller" value="&lt;b style=&quot;font-size:16px;&quot;&gt;Controller&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:11px;&quot; color=&quot;#1E3A8A&quot;&gt;FastAPI API Layer (museum-guide/backend/app/api/)&lt;/font&gt;" style="swimlane;fontStyle=0;childLayout=stackLayout;horizontal=1;startSize=52;horizontalStack=0;resizeParent=1;resizeParentMax=0;resizeLast=0;collapsible=0;marginBottom=0;whiteSpace=wrap;html=1;fillColor=#7DD3FC;strokeColor=#0284C7;strokeWidth=2.5;rounded=1;arcSize=8;shadow=1;" vertex="1" parent="1">
          <mxGeometry x="90" y="280" width="520" height="270" as="geometry" />
        </mxCell>
        <mxCell id="controller_body" value="• Tiếp nhận HTTP Request &amp;amp; phân quyền phiên (deps.py, security.py)&lt;br&gt;• Kiểm định dữ liệu đầu vào bằng Pydantic schemas&lt;br&gt;• Điều phối nghiệp vụ tài khoản, vé &amp;amp; quản trị:&lt;br&gt;&amp;nbsp;&amp;nbsp;accounts.py · tickets.py · visitor_workspace.py · admin_operations.py&lt;br&gt;• Điều phối nội dung, thuyết minh &amp;amp; trợ lý AI:&lt;br&gt;&amp;nbsp;&amp;nbsp;chat.py · narration.py · story.py · topics.py · images.py · editorial.py" style="text;strokeColor=none;fillColor=#FFFFFF;align=left;verticalAlign=top;spacingLeft=14;spacingRight=12;spacingTop=12;overflow=hidden;rotatable=0;points=[[0,0.5],[1,0.5]];portConstraint=eastwest;whiteSpace=wrap;html=1;fontSize=12.5;fontColor=#1E293B;lineHeight=155;" vertex="1" parent="controller">
          <mxGeometry y="52" width="520" height="218" as="geometry" />
        </mxCell>

        <!-- View (Swimlane) -->
        <mxCell id="view" value="&lt;b style=&quot;font-size:16px;&quot;&gt;View&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:11px;&quot; color=&quot;#1E3A8A&quot;&gt;React + TypeScript SPA (frontend/src/)&lt;/font&gt;" style="swimlane;fontStyle=0;childLayout=stackLayout;horizontal=1;startSize=52;horizontalStack=0;resizeParent=1;resizeParentMax=0;resizeLast=0;collapsible=0;marginBottom=0;whiteSpace=wrap;html=1;fillColor=#7DD3FC;strokeColor=#0284C7;strokeWidth=2.5;rounded=1;arcSize=8;shadow=1;" vertex="1" parent="1">
          <mxGeometry x="990" y="280" width="520" height="270" as="geometry" />
        </mxCell>
        <mxCell id="view_body" value="• Hiển thị giao diện động theo trạng thái &amp;amp; đa ngôn ngữ (VI/EN/ZH)&lt;br&gt;• Bản đồ 6 khu di tích &amp;amp; Nhà trưng bày 4 gian:&lt;br&gt;&amp;nbsp;&amp;nbsp;Museum.tsx · Zones.tsx · MapCamera.tsx · ZoneLayout.tsx&lt;br&gt;• Trợ lý AI streaming &amp;amp; trình phát thuyết minh:&lt;br&gt;&amp;nbsp;&amp;nbsp;Assistant.tsx · ChatDock.tsx · Narration.tsx · IntroVideoPlayer.tsx&lt;br&gt;• Cổng vé, QR Camera, Hồ sơ &amp;amp; Quản trị:&lt;br&gt;&amp;nbsp;&amp;nbsp;VisitPortal.tsx · QrCamera.tsx · AdminWorkspace.tsx · AuthView.tsx" style="text;strokeColor=none;fillColor=#FFFFFF;align=left;verticalAlign=top;spacingLeft=14;spacingRight=12;spacingTop=12;overflow=hidden;rotatable=0;points=[[0,0.5],[1,0.5]];portConstraint=eastwest;whiteSpace=wrap;html=1;fontSize=12.5;fontColor=#1E293B;lineHeight=150;" vertex="1" parent="view">
          <mxGeometry y="52" width="520" height="218" as="geometry" />
        </mxCell>

        <!-- Model (Swimlane) -->
        <mxCell id="model" value="&lt;b style=&quot;font-size:16px;&quot;&gt;Model&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;font-size:11px;&quot; color=&quot;#1E3A8A&quot;&gt;Business Logic, AI/RAG Services &amp;amp; Databases (app/services/ &amp;amp; app/database/)&lt;/font&gt;" style="swimlane;fontStyle=0;childLayout=stackLayout;horizontal=1;startSize=52;horizontalStack=0;resizeParent=1;resizeParentMax=0;resizeLast=0;collapsible=0;marginBottom=0;whiteSpace=wrap;html=1;fillColor=#7DD3FC;strokeColor=#0284C7;strokeWidth=2.5;rounded=1;arcSize=8;shadow=1;" vertex="1" parent="1">
          <mxGeometry x="400" y="690" width="800" height="250" as="geometry" />
        </mxCell>
        <mxCell id="model_body" value="• Xử lý nghiệp vụ &amp;amp; AI: rag_service.py · retrieval_service.py · llm_service.py (Groq/Gemini)&lt;br&gt;&amp;nbsp;&amp;nbsp;tts_service.py (TinyVoca/Piper) · visit_wallet.py · live_events.py (SSE)&lt;br&gt;• SQLite + Vector Index: museum-guide.db (1.007 đoạn tư liệu, 87 ảnh), NumPy E5&lt;br&gt;• PostgreSQL 17 (visitor_models.py, SQLAlchemy): accounts · tickets · ticket_items · visits · journeys · admin_audit_logs" style="text;strokeColor=none;fillColor=#FFFFFF;align=left;verticalAlign=top;spacingLeft=14;spacingRight=12;spacingTop=14;overflow=hidden;rotatable=0;points=[[0,0.5],[1,0.5]];portConstraint=eastwest;whiteSpace=wrap;html=1;fontSize=12.5;fontColor=#1E293B;lineHeight=160;" vertex="1" parent="model">
          <mxGeometry y="52" width="800" height="198" as="geometry" />
        </mxCell>

        <!-- Edge 1: Browser -> Controller -->
        <mxCell id="e_b2c" value="&lt;b&gt;HTTP Request&lt;/b&gt;&lt;br&gt;REST / API (/mg/api/*)" style="edgeStyle=none;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;strokeColor=#0F172A;strokeWidth=2;endArrow=block;endFill=1;fontSize=12;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="browser" target="controller">
          <mxGeometry x="-0.05" y="10" relative="1" as="geometry">
            <mxPoint as="offset" />
          </mxGeometry>
        </mxCell>

        <!-- Edge 2: View -> Browser -->
        <mxCell id="e_v2b" value="&lt;b&gt;Render UI / Audio / SSE&lt;/b&gt;&lt;br&gt;Hiển thị lên trình duyệt" style="edgeStyle=none;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;strokeColor=#0F172A;strokeWidth=2;endArrow=block;endFill=1;fontSize=12;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="view" target="browser">
          <mxGeometry x="0.05" y="10" relative="1" as="geometry">
            <mxPoint as="offset" />
          </mxGeometry>
        </mxCell>

        <!-- Edge 3: Controller -> View -->
        <mxCell id="e_c2v" value="&lt;b&gt;JSON Response / View State&lt;/b&gt;&lt;br&gt;(Form to display / Route)" style="edgeStyle=none;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;strokeColor=#0369A1;strokeWidth=2;endArrow=block;endFill=1;fontSize=12;fontColor=#0369A1;exitX=1;exitY=0.35;exitDx=0;exitDy=0;entryX=0;entryY=0.35;entryDx=0;entryDy=0;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="controller" target="view">
          <mxGeometry y="22" relative="1" as="geometry">
            <mxPoint as="offset" />
          </mxGeometry>
        </mxCell>

        <!-- Edge 4: View -> Controller -->
        <mxCell id="e_v2c" value="&lt;b&gt;User Events&lt;/b&gt;&lt;br&gt;(Đặt vé, quét QR, hỏi AI, quản trị)" style="edgeStyle=none;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;strokeColor=#0F172A;strokeWidth=2;endArrow=block;endFill=1;fontSize=12;exitX=0;exitY=0.72;exitDx=0;exitDy=0;entryX=1;entryY=0.72;entryDx=0;entryDy=0;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="view" target="controller">
          <mxGeometry y="24" relative="1" as="geometry">
            <mxPoint as="offset" />
          </mxGeometry>
        </mxCell>

        <!-- Edge 5: Controller -> Model -->
        <mxCell id="e_c2m" value="&lt;b&gt;Update request&lt;/b&gt;&lt;br&gt;Ghi đơn vé, trừ lượt,&lt;br&gt;lưu chat &amp;amp; nhật ký" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;strokeColor=#0F172A;strokeWidth=2;endArrow=block;endFill=1;fontSize=12;exitX=0.3;exitY=1;exitDx=0;exitDy=0;entryX=0;entryY=0.55;entryDx=0;entryDy=0;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="controller" target="model">
          <mxGeometry x="-0.25" y="-12" relative="1" as="geometry">
            <mxPoint as="offset" />
          </mxGeometry>
        </mxCell>

        <!-- Edge 6: Model -> View (Change notification SSE) -->
        <mxCell id="e_m2v" value="&lt;b&gt;Change notification&lt;/b&gt;&lt;br&gt;SSE: /chat/stream,&lt;br&gt;/account/events" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;strokeColor=#047857;strokeWidth=2;endArrow=block;endFill=1;fontSize=12;fontColor=#047857;exitX=0.86;exitY=0;exitDx=0;exitDy=0;entryX=0.19;entryY=1;entryDx=0;entryDy=0;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="model" target="view">
          <mxGeometry x="0.05" y="-65" relative="1" as="geometry">
            <mxPoint as="offset" />
          </mxGeometry>
        </mxCell>

        <!-- Edge 7: View -> Model (Refresh / State query) -->
        <mxCell id="e_v2m" value="&lt;b&gt;Refresh / State query&lt;/b&gt;&lt;br&gt;GET zones, images,&lt;br&gt;access &amp;amp; audio cache" style="edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;strokeColor=#0F172A;strokeWidth=2;endArrow=block;endFill=1;fontSize=12;exitX=0.72;exitY=1;exitDx=0;exitDy=0;entryX=1;entryY=0.55;entryDx=0;entryDy=0;labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="view" target="model">
          <mxGeometry x="-0.25" y="15" relative="1" as="geometry">
            <mxPoint as="offset" />
          </mxGeometry>
        </mxCell>
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
"""
    OUT_DRAWIO.write_text(xml.strip() + "\n", encoding="utf-8")
    print(f"Saved MVC Draw.io to {OUT_DRAWIO}")


def main() -> None:
    generate_png()
    generate_drawio()


if __name__ == "__main__":
    main()
