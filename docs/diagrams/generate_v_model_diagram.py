#!/usr/bin/env python3
"""Tạo sơ đồ kiến trúc kiểm thử V-Model & CI/CD chất lượng cao (PNG) cho báo cáo."""
from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT_PATH = Path(__file__).resolve().parent / "v_model_architecture.png"

FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


def font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_MONO if mono else (FONT_BOLD if bold else FONT_REG)
    return ImageFont.truetype(path, size)


def draw_centered_text(
    draw: ImageDraw.ImageDraw,
    box: tuple[float, float, float, float],
    lines: list[tuple[str, ImageFont.FreeTypeFont, str]],
    line_gap: int = 8,
) -> None:
    x0, y0, x1, y1 = box
    cx = (x0 + x1) / 2
    heights = []
    widths = []
    for text, fnt, _ in lines:
        bbox = draw.textbbox((0, 0), text, font=fnt)
        widths.append(bbox[2] - bbox[0])
        heights.append(bbox[3] - bbox[1])
    total_h = sum(heights) + line_gap * (len(lines) - 1)
    y = y0 + (y1 - y0 - total_h) / 2
    for (text, fnt, color), w, h in zip(lines, widths, heights):
        draw.text((cx - w / 2, y), text, font=fnt, fill=color)
        y += h + line_gap


def draw_arrow_horizontal(
    draw: ImageDraw.ImageDraw,
    x1: float,
    x2: float,
    y: float,
    color: str,
    width: int = 4,
    double_headed: bool = True,
    head: int = 14,
) -> None:
    draw.line([(x1 + (head if double_headed else 0), y), (x2 - head, y)], fill=color, width=width)
    # Right arrowhead
    draw.polygon([(x2, y), (x2 - head, y - head * 0.6), (x2 - head, y + head * 0.6)], fill=color)
    # Left arrowhead
    if double_headed:
        draw.polygon([(x1, y), (x1 + head, y - head * 0.6), (x1 + head, y + head * 0.6)], fill=color)


def draw_slanted_arrow(
    draw: ImageDraw.ImageDraw,
    p1: tuple[float, float],
    p2: tuple[float, float],
    color: str,
    width: int = 6,
    head: int = 18,
) -> None:
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    ux, uy = dx / length, dy / length
    px, py = -uy, ux

    ex, ey = x2 - ux * head, y2 - uy * head
    draw.line([(x1, y1), (ex, ey)], fill=color, width=width)
    draw.polygon(
        [
            (x2, y2),
            (ex + px * head * 0.55, ey + py * head * 0.55),
            (ex - px * head * 0.55, ey - py * head * 0.55),
        ],
        fill=color,
    )


def paste_rotated_label(
    img: Image.Image,
    text: str,
    fnt: ImageFont.FreeTypeFont,
    color: str,
    center: tuple[float, float],
    angle_deg: float,
) -> None:
    tmp = Image.new("RGBA", (900, 120), (255, 255, 255, 0))
    d = ImageDraw.Draw(tmp)
    bbox = d.textbbox((0, 0), text, font=fnt)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((900 - tw) / 2, (120 - th) / 2), text, font=fnt, fill=color)
    rot = tmp.rotate(angle_deg, resample=Image.Resampling.BICUBIC, expand=True)
    rw, rh = rot.size
    img.paste(rot, (int(center[0] - rw / 2), int(center[1] - rh / 2)), rot)


def main() -> None:
    W, H = 2400, 1470
    img = Image.new("RGBA", (W, H), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    # ---- Header ----
    draw_centered_text(
        draw,
        (0, 34, W, 140),
        [
            ("KIẾN TRÚC KIỂM THỬ V-MODEL & PIPELINE CI/CD", font(44, bold=True), "#0F172A"),
            ("Dự án Vĩ tuyến 17 · Di sản số — Ánh xạ Verification ↔ Validation theo 4 tầng kiểm thử", font(24), "#475569"),
        ],
        line_gap=10,
    )

    # Subtle divider under header
    draw.line([(120, 152), (W - 120, 152)], fill="#E2E8F0", width=2)

    # ---- V-Model 4 Tiers ----
    # Geometry: 4 rows stepping inward from top to bottom
    box_w = 640
    box_h = 152
    row_gap = 26
    start_y = 192
    step_x = 76  # inward shift per level
    left_base_x = 135
    right_base_x = W - 135 - box_w

    left_tiers = [
        (
            "1. REQUIREMENT GATHERING",
            "DAC_TA_YEU_CAU.md (v2.1) · Use Case",
            "US-01..10 · FR-01..15 · BR-01..11 · NFR-01..09",
            "#3B82F6",  # light-mid blue
            "#1D4ED8",
        ),
        (
            "2. SYSTEM ANALYSIS",
            "Kiến trúc tổng quan · 6 khu di tích",
            "Luồng nghiệp vụ 6.1–6.3 · Yêu cầu hiệu năng ≤ 3s",
            "#2563EB",
            "#1E40AF",
        ),
        (
            "3. SOFTWARE DESIGN",
            "CSDL (SQLite + PostgreSQL 17) · API /mg/api/*",
            "Kiến trúc RAG Hybrid · SSE Stream · TTS Fallback",
            "#1D4ED8",
            "#1E3A8A",
        ),
        (
            "4. MODULE DESIGN",
            "Frontend: React Components (frontend/src/*)",
            "Backend: FastAPI Services (backend/app/*)",
            "#1E3A8A",
            "#172554",
        ),
    ]

    right_tiers = [
        (
            "4. ACCEPTANCE TESTING (UAT)",
            "AC-01..AC-13 · docs/testing/UAT_CHECKLIST.md",
            "Eval Chatbot (tests/evaluation/) · Nghiệm thu VPS HTTPS",
            "#10B981",  # emerald
            "#047857",
        ),
        (
            "3. SYSTEM TESTING",
            "pytest -m system (Luồng đầu–cuối & NFR-08)",
            "Đặt vé → QR → Tham quan → Hành trình · Compose Check",
            "#059669",
            "#065F46",
        ),
        (
            "2. INTEGRATION TESTING",
            "pytest -m integration (API + RAG + PostgreSQL 17)",
            "npm run test:integration (SPA app.test.tsx)",
            "#047857",
            "#064E3B",
        ),
        (
            "1. UNIT TESTING",
            "pytest -m unit (16 file cô lập, mock LLM/TTS)",
            "npm run test:unit (10 file Vitest) + tsc/vite build",
            "#065F46",
            "#022C22",
        ),
    ]

    bridge_labels = [
        "RTM.md · Nghiệm thu yêu cầu",
        "Kiểm chứng kiến trúc & luồng",
        "Kiểm chứng hợp đồng API & DB",
        "Kiểm chứng logic từng module",
    ]

    for i in range(4):
        y0 = start_y + i * (box_h + row_gap)
        y1 = y0 + box_h
        lx0 = left_base_x + i * step_x
        lx1 = lx0 + box_w
        rx0 = right_base_x - i * step_x
        rx1 = rx0 + box_w

        # Left card (Verification)
        l_title, l_sub1, l_sub2, l_fill, l_border = left_tiers[i]
        draw.rounded_rectangle([lx0, y0, lx1, y1], radius=18, fill=l_fill, outline=l_border, width=3)
        draw_centered_text(
            draw,
            (lx0 + 18, y0 + 10, lx1 - 18, y1 - 10),
            [
                (l_title, font(24, bold=True), "#FFFFFF"),
                (l_sub1, font(20), "#EFF6FF"),
                (l_sub2, font(18), "#DBEAFE"),
            ],
            line_gap=8,
        )

        # Right card (Validation)
        r_title, r_sub1, r_sub2, r_fill, r_border = right_tiers[i]
        draw.rounded_rectangle([rx0, y0, rx1, y1], radius=18, fill=r_fill, outline=r_border, width=3)
        draw_centered_text(
            draw,
            (rx0 + 18, y0 + 10, rx1 - 18, y1 - 10),
            [
                (r_title, font(24, bold=True), "#FFFFFF"),
                (r_sub1, font(20), "#ECFDF5"),
                (r_sub2, font(18), "#D1FAE5"),
            ],
            line_gap=8,
        )

        # Horizontal double arrow connecting left <-> right
        cy = (y0 + y1) / 2
        gap_x1 = lx1 + 16
        gap_x2 = rx0 - 16
        draw_arrow_horizontal(draw, gap_x1, gap_x2, cy, color="#64748B", width=4, double_headed=True, head=14)

        # Pill label on top of arrow (when wide enough, else slightly above arrow)
        label = bridge_labels[i]
        lf = font(18, bold=True)
        lb = draw.textbbox((0, 0), label, font=lf)
        lw, lh = lb[2] - lb[0], lb[3] - lb[1]
        mid_x = (gap_x1 + gap_x2) / 2
        if (gap_x2 - gap_x1) > lw + 60:
            pill = [mid_x - lw / 2 - 14, cy - lh / 2 - 8, mid_x + lw / 2 + 14, cy + lh / 2 + 8]
            draw.rounded_rectangle(pill, radius=12, fill="#FFFFFF", outline="#CBD5E1", width=2)
            draw.text((mid_x - lw / 2, cy - lh / 2 - 1), label, font=lf, fill="#334155")
        else:
            pill = [mid_x - lw / 2 - 12, cy - lh - 22, mid_x + lw / 2 + 12, cy - 8]
            draw.rounded_rectangle(pill, radius=10, fill="#FFFFFF", outline="#CBD5E1", width=2)
            draw.text((mid_x - lw / 2, cy - lh - 15), label, font=lf, fill="#334155")

    # ---- Bottom Vertex: CODING ----
    coding_y0 = start_y + 4 * (box_h + row_gap) + 8
    coding_y1 = coding_y0 + 132
    coding_w = 1080
    coding_x0 = (W - coding_w) / 2
    coding_x1 = coding_x0 + coding_w

    draw.rounded_rectangle(
        [coding_x0, coding_y0, coding_x1, coding_y1],
        radius=20,
        fill="#0F172A",
        outline="#F59E0B",
        width=4,
    )
    draw_centered_text(
        draw,
        (coding_x0 + 20, coding_y0 + 12, coding_x1 - 20, coding_y1 - 12),
        [
            ("CODING & IMPLEMENTATION (ĐÁY CHỮ V)", font(26, bold=True), "#FBBF24"),
            ("Frontend (React · TypeScript · Vite)   |   Backend (FastAPI · Python 3.12 · RAG · TTS)   |   Docker", font(20), "#F8FAFC"),
            ("Kiểm thử hoàn toàn độc lập — không can thiệp runtime hay chất lượng câu trả lời Chatbot", font(18), "#94A3B8"),
        ],
        line_gap=8,
    )

    # Connector arrows from Module Design -> Coding -> Unit Testing
    mod_lx_center = left_base_x + 3 * step_x + box_w / 2
    unit_rx_center = right_base_x - 3 * step_x + box_w / 2
    row4_y1 = start_y + 3 * (box_h + row_gap) + box_h
    draw_slanted_arrow(draw, (mod_lx_center + 40, row4_y1 + 4), (coding_x0 + 240, coding_y0 - 4), "#1E3A8A", width=5, head=15)
    draw_slanted_arrow(draw, (coding_x1 - 240, coding_y0 - 4), (unit_rx_center - 40, row4_y1 + 4), "#065F46", width=5, head=15)

    # ---- Outer Slanted Phase Arrows (Verification down, Validation up) ----
    # Left arrow along outer slope
    la_p1 = (90, start_y + 10)
    la_p2 = (90 + 3.4 * step_x, row4_y1 + 15)
    draw_slanted_arrow(draw, la_p1, la_p2, "#2563EB", width=7, head=22)
    angle_left = -math.degrees(math.atan2(la_p2[1] - la_p1[1], la_p2[0] - la_p1[0]))
    paste_rotated_label(
        img,
        "VERIFICATION PHASE (Đặc tả & Thiết kế)",
        font(22, bold=True),
        "#1D4ED8",
        ((la_p1[0] + la_p2[0]) / 2 - 42, (la_p1[1] + la_p2[1]) / 2 + 24),
        angle_left,
    )

    # Right arrow along outer slope (pointing upward)
    ra_p1 = (W - 90 - 3.4 * step_x, row4_y1 + 15)
    ra_p2 = (W - 90, start_y + 10)
    draw_slanted_arrow(draw, ra_p1, ra_p2, "#059669", width=7, head=22)
    angle_right = -math.degrees(math.atan2(ra_p2[1] - ra_p1[1], ra_p2[0] - ra_p1[0]))
    paste_rotated_label(
        img,
        "VALIDATION PHASE (Kiểm thử phân tầng)",
        font(22, bold=True),
        "#047857",
        ((ra_p1[0] + ra_p2[0]) / 2 + 42, (ra_p1[1] + ra_p2[1]) / 2 + 24),
        angle_right,
    )

    # ---- Bottom Panel: Automated CI/CD Pipeline Mapping ----
    panel_x0, panel_y0 = 110, coding_y1 + 42
    panel_x1, panel_y1 = W - 110, H - 54
    draw.rounded_rectangle([panel_x0, panel_y0, panel_x1, panel_y1], radius=22, fill="#F8FAFC", outline="#CBD5E1", width=3)

    draw.text(
        (panel_x0 + 32, panel_y0 + 20),
        "THỰC THI TỰ ĐỘNG TRÊN GITHUB ACTIONS CI/CD (.github/workflows/ci.yml → cd.yml)",
        font=font(22, bold=True),
        fill="#0F172A",
    )

    stages = [
        ("1. UNIT GATE", "ci.yml · Tầng 1", "FE build + test:unit\nBE pytest -m unit", "#EFF6FF", "#3B82F6", "#1E40AF"),
        ("2. INTEGRATION GATE", "ci.yml · Tầng 2", "FE test:integration\nBE -m integration + PostgreSQL 17", "#ECFDF5", "#10B981", "#065F46"),
        ("3. SYSTEM GATE", "ci.yml · Tầng 3", "BE pytest -m system\nCompose dev & prod check", "#F0FDFA", "#14B8A6", "#115E59"),
        ("4. CD & UAT", "cd.yml · Tầng 4", "Build GHCR → Deploy VPS\nNghiệm thu AC-01..13 HTTPS", "#FFFBEB", "#F59E0B", "#92400E"),
    ]

    s_count = len(stages)
    inner_margin = 36
    arrow_space = 56
    usable_w = (panel_x1 - panel_x0) - 2 * inner_margin - arrow_space * (s_count - 1)
    card_w = usable_w / s_count
    card_y0 = panel_y0 + 68
    card_y1 = panel_y1 - 28

    for idx, (st_title, st_badge, st_body, st_bg, st_border, st_color) in enumerate(stages):
        cx0 = panel_x0 + inner_margin + idx * (card_w + arrow_space)
        cx1 = cx0 + card_w
        draw.rounded_rectangle([cx0, card_y0, cx1, card_y1], radius=16, fill=st_bg, outline=st_border, width=3)
        b1, b2 = st_body.split("\n")
        draw_centered_text(
            draw,
            (cx0 + 12, card_y0 + 10, cx1 - 12, card_y1 - 10),
            [
                (st_title, font(21, bold=True), st_color),
                (st_badge, font(17, bold=True), "#475569"),
                (b1, font(18), "#1E293B"),
                (b2, font(18), "#1E293B"),
            ],
            line_gap=7,
        )
        if idx < s_count - 1:
            ax1 = cx1 + 8
            ax2 = cx1 + arrow_space - 8
            ay = (card_y0 + card_y1) / 2
            draw_arrow_horizontal(draw, ax1, ax2, ay, color="#64748B", width=4, double_headed=False, head=14)

    # Footer note
    draw.text(
        (panel_x0, H - 38),
        "Nguồn: docs/testing/V_MODEL_TEST_PLAN.md · docs/testing/RTM.md · docs/diagrams/generate_v_model_diagram.py",
        font=font(16),
        fill="#64748B",
    )

    img.convert("RGB").save(OUT_PATH, format="PNG", dpi=(300, 300))
    print(f"Saved V-Model diagram to {OUT_PATH} ({W}x{H}px)")


if __name__ == "__main__":
    main()
