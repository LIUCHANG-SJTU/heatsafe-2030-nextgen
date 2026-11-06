#!/usr/bin/env python3
"""Build the editable HeatSafe 2030 competition deck.

The source deck is treated as a visual asset library. This generator keeps the
science values in the frozen analysis JSON and rebuilds the presentation with
native PowerPoint shapes/charts wherever possible.
"""

from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps
from pptx import Presentation
from pptx.chart.data import ChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
ASSETS = REPORTS / "ppt_assets"
DATA_PATH = ROOT / "data/processed/analysis/heatsafe_demo_v1_2026.json"
OUT = REPORTS / "HeatSafe2030_UN_Data_Marathon_CN_final_polished.pptx"

W = 13.333
H = 7.5

NAVY = RGBColor(7, 22, 42)
NAVY_2 = RGBColor(24, 42, 64)
CORAL = RGBColor(232, 83, 63)
ORANGE = RGBColor(243, 156, 53)
GREEN = RGBColor(39, 174, 96)
PURPLE = RGBColor(126, 87, 194)
BLUE_GRAY = RGBColor(126, 151, 176)
INK = RGBColor(21, 37, 56)
MUTED = RGBColor(90, 108, 126)
LIGHT = RGBColor(245, 247, 249)
LINE = RGBColor(215, 224, 234)
WHITE = RGBColor(255, 255, 255)
PALE_CORAL = RGBColor(255, 241, 237)
PALE_GREEN = RGBColor(232, 247, 239)
PALE_BLUE = RGBColor(232, 239, 246)
FONT_BODY = "Noto Sans CJK SC"
FONT_DATA = "Aptos Mono"


def rgb(hex_value: str) -> RGBColor:
    hex_value = hex_value.lstrip("#")
    return RGBColor(int(hex_value[0:2], 16), int(hex_value[2:4], 16), int(hex_value[4:6], 16))


def inch(v: float) -> Inches:
    return Inches(v)


def set_cell_text(cell, text: str, size=16, color=INK, bold=False, font=FONT_BODY):
    cell.text = ""
    p = cell.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    run = p.add_run()
    run.text = text
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def set_notes(slide, text: str):
    tf = slide.notes_slide.notes_text_frame
    tf.clear()
    tf.text = text


def add_text(slide, text: str, x: float, y: float, w: float, h: float, *, size=18,
             color=INK, bold=False, font=FONT_BODY, align=PP_ALIGN.LEFT,
             valign=MSO_ANCHOR.TOP, margin=0.04, fill=None, line=None,
             radius=False, italic=False):
    shape = slide.shapes.add_shape(
        MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE if radius else MSO_AUTO_SHAPE_TYPE.RECTANGLE,
        inch(x), inch(y), inch(w), inch(h),
    )
    shape.text_frame.clear()
    shape.text_frame.word_wrap = True
    shape.text_frame.margin_left = inch(margin)
    shape.text_frame.margin_right = inch(margin)
    shape.text_frame.margin_top = inch(margin)
    shape.text_frame.margin_bottom = inch(margin)
    shape.text_frame.vertical_anchor = valign
    p = shape.text_frame.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = font
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    if fill is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(0.8)
    return shape


def add_line(slide, x1, y1, x2, y2, color=LINE, width=1.0):
    line = slide.shapes.add_connector(1, inch(x1), inch(y1), inch(x2), inch(y2))
    line.line.color.rgb = color
    line.line.width = Pt(width)
    return line


def add_header(slide, section: str, page: int, *, dark=False):
    # A restrained header makes the deck feel like one designed system.
    bg = NAVY if dark else LIGHT
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = bg
    if not dark:
        add_line(slide, 0, 0.06, W, 0.06, CORAL, 3.0)
        add_line(slide, 0, 0.11, W, 0.11, GREEN, 1.2)
    else:
        add_line(slide, 0, H - 0.12, W, H - 0.12, CORAL, 3.0)
    add_text(slide, "HS", 0.27, 0.22, 0.38, 0.34, size=9, color=WHITE, bold=True,
             font=FONT_DATA, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
             fill=NAVY if not dark else CORAL, line=None, margin=0)
    add_text(slide, "HeatSafe 2030", 0.76, 0.21, 1.65, 0.2, size=11, color=WHITE if dark else NAVY,
             bold=True, margin=0)
    add_text(slide, "Urban heat resilience · action intelligence", 0.76, 0.42, 3.1, 0.14,
             size=7.5, color=RGBColor(199, 209, 219) if dark else MUTED,
             font=FONT_DATA, margin=0)
    add_text(slide, section.upper(), 10.55, 0.28, 1.45, 0.16, size=8.5,
             color=GREEN if not dark else RGBColor(173, 229, 194), font=FONT_DATA,
             align=PP_ALIGN.RIGHT, margin=0)
    add_text(slide, f"{page:02d}", 12.25, 0.27, 0.55, 0.18, size=8.5,
             color=CORAL if not dark else WHITE, font=FONT_DATA, align=PP_ALIGN.RIGHT, margin=0)
    if not dark:
        add_line(slide, 0.27, H - 0.38, W - 0.27, H - 0.38, LINE, 0.8)
        add_text(slide, "2026 UN Data Marathon China · HeatSafe 2030", 0.28, H - 0.31, 4.0, 0.13,
                 size=7.5, color=MUTED, font=FONT_DATA, margin=0)


def add_title(slide, eyebrow: str, title: str, subtitle: str | None = None, *, y=0.82, title_size=31):
    add_text(slide, eyebrow.upper(), 0.62, y, 5.5, 0.18, size=9, color=MUTED, font=FONT_DATA, margin=0)
    add_text(slide, title, 0.62, y + 0.25, 12.0, 0.58, size=title_size, color=NAVY, bold=True, margin=0)
    if subtitle:
        add_text(slide, subtitle, 0.64, y + 0.91, 11.7, 0.42, size=17.5, color=MUTED, margin=0)


def add_pill(slide, label: str, x, y, w, fill=PALE_GREEN, color=GREEN, size=11):
    return add_text(slide, label, x, y, w, 0.27, size=size, color=color, bold=True,
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, fill=fill,
                    line=None, radius=True, margin=0.02)


def add_card(slide, x, y, w, h, title, body="", *, accent=CORAL, fill=WHITE,
             title_size=17, body_size=14.5, body_color=MUTED, title_color=NAVY, icon=None):
    card = add_text(slide, "", x, y, w, h, fill=fill, line=LINE, radius=True, margin=0)
    add_text(slide, "", x, y, 0.07, h, fill=accent, line=None, radius=True, margin=0)
    left = x + 0.23
    if icon:
        add_text(slide, icon, left, y + 0.20, 0.38, 0.38, size=18, color=accent, bold=True,
                 font=FONT_DATA, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
                 fill=WHITE, line=LINE, radius=True, margin=0)
        left += 0.55
    add_text(slide, title, left, y + 0.18, w - (left - x) - 0.18, 0.34, size=title_size,
             color=title_color, bold=True, margin=0)
    if body:
        add_text(slide, body, left, y + 0.63, w - (left - x) - 0.22, h - 0.78, size=body_size,
                 color=body_color, margin=0)
    return card


def add_arrow(slide, x, y, w=0.32, color=CORAL):
    return add_text(slide, "→", x, y, w, 0.34, size=22, color=color, bold=True,
                    font=FONT_DATA, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0)


def add_picture(slide, path: Path, x, y, w, h, *, line=LINE):
    # Preserve the source aspect ratio; stretching product screenshots makes the
    # map geometry and UI controls visually misleading.
    with Image.open(path) as im:
        src_w, src_h = im.size
    scale = min(w / src_w, h / src_h)
    draw_w, draw_h = src_w * scale, src_h * scale
    draw_x, draw_y = x + (w - draw_w) / 2, y + (h - draw_h) / 2
    if line:
        frame = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, inch(x), inch(y), inch(w), inch(h))
        frame.fill.background()
        frame.line.color.rgb = line
        frame.line.width = Pt(1.0)
    pic = slide.shapes.add_picture(str(path), inch(draw_x), inch(draw_y), width=inch(draw_w), height=inch(draw_h))
    return pic


def copy_and_crop_assets():
    ASSETS.mkdir(parents=True, exist_ok=True)
    source_map = {
        "overview": REPORTS / "screenshots/m5d2_zh_1920_overview.png",
        "priority": REPORTS / "screenshots/m5d2_zh_1440_priority_actions.png",
        "agent": REPORTS / "screenshots/m5d2_zh_1440_agent_actions.png",
        "english": REPORTS / "screenshots/m5d2_en_1440_overview.png",
    }
    for name, src in source_map.items():
        shutil.copy2(src, ASSETS / src.name)

    def crop(name, src_name, box, out_size=None):
        im = Image.open(ASSETS / src_name).convert("RGB")
        im = im.crop(box)
        if out_size:
            im = ImageOps.contain(im, out_size)
        im.save(ASSETS / name, quality=95)

    # Crops intentionally preserve the real map/panel relationship while removing browser chrome.
    crop("hangzhou_map_panel.png", "m5d2_zh_1920_overview.png", (170, 455, 1770, 1080))
    crop("selected_grid_detail.png", "m5d2_zh_1440_priority_actions.png", (760, 90, 1430, 885))
    crop("action_cards.png", "m5d2_zh_1440_priority_actions.png", (700, 90, 1435, 885))
    crop("agent_compare.png", "m5d2_zh_1440_agent_actions.png", (650, 80, 1435, 885))
    crop("overview_map_only.png", "m5d2_zh_1920_overview.png", (175, 485, 1320, 1080))
    return {
        "map_panel": ASSETS / "hangzhou_map_panel.png",
        "selected": ASSETS / "selected_grid_detail.png",
        "actions": ASSETS / "action_cards.png",
        "agent": ASSETS / "agent_compare.png",
        "map": ASSETS / "overview_map_only.png",
    }


def make_heatmap_asset(data):
    """Create a clean square heatmap from the frozen 400-grid JSON."""
    size = 820
    margin = 88
    grid_px = 30
    map_px = grid_px * 20
    im = Image.new("RGB", (size, size), (250, 252, 253))
    d = ImageDraw.Draw(im)
    land = [g["risk_score"] for g in data["grids"] if g["analysis_status"] == "ANALYZABLE_LAND"]
    lo, hi = min(land), max(land)
    selected = "M4B-R-5EEC8B7710-G-R16-C13"

    def heat_color(value):
        t = max(0.0, min(1.0, value / 100.0))
        stops = [(0.0, (255, 248, 218)), (0.5, (250, 194, 98)), (0.7, (240, 137, 55)), (0.85, (222, 68, 51)), (1.0, (119, 24, 36))]
        for (a, ca), (b, cb) in zip(stops, stops[1:]):
            if t <= b:
                u = (t - a) / (b - a)
                return tuple(int(ca[k] + u * (cb[k] - ca[k])) for k in range(3))
        return stops[-1][1]

    d.text((margin, 28), "RELATIVE HEAT RISK", fill=(7, 22, 42))
    d.text((margin, 52), "20 × 20 grid · 250 m · 0–100", fill=(90, 108, 126))
    for g in data["grids"]:
        row, col = int(g["row"]), int(g["column"])
        x0, y0 = margin + col * grid_px, margin + row * grid_px
        x1, y1 = x0 + grid_px, y0 + grid_px
        if g["analysis_status"] == "NON_URBAN_WATER":
            fill = (126, 151, 176)
        elif g["analysis_status"] == "ANALYZABLE_LAND":
            fill = heat_color(float(g["risk_score"]))
        else:
            fill = (218, 225, 232)
        d.rectangle((x0, y0, x1, y1), fill=fill, outline=(255, 255, 255), width=1)
        if g["grid_id"] == selected:
            d.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), outline=(7, 22, 42), width=3)
    # Legend
    lx, ly, lw, lh = margin, margin + map_px + 35, 420, 20
    for i in range(lw):
        d.line((lx + i, ly, lx + i, ly + lh), fill=heat_color(i / lw * 100.0), width=1)
    d.rectangle((lx, ly, lx + lw, ly + lh), outline=(90, 108, 126), width=1)
    d.text((lx, ly + 28), "0", fill=(90, 108, 126))
    d.text((lx + lw // 2 - 8, ly + 28), "50", fill=(90, 108, 126))
    d.text((lx + lw - 24, ly + 28), "100", fill=(90, 108, 126))
    d.rectangle((lx + lw + 35, ly, lx + lw + 55, ly + lh), fill=(126, 151, 176))
    d.text((lx + lw + 65, ly + 2), "water excluded", fill=(90, 108, 126))
    d.text((margin, size - 38), "Top-1 outlined · values from frozen science JSON", fill=(90, 108, 126))
    path = ASSETS / "risk_heatmap_20x20.png"
    im.save(path, quality=95)
    return path


def risk_stats(data):
    land = [g for g in data["grids"] if g["analysis_status"] == "ANALYZABLE_LAND"]
    bins = [(0, 20), (20, 40), (40, 60), (60, 70), (70, 80), (80, 85), (85, 90), (90, 100.01)]
    labels = ["0-20", "20-40", "40-60", "60-70", "70-80", "80-85", "85-90", "90-100"]
    counts = [sum(lo <= g["risk_score"] < hi for g in land) for lo, hi in bins]
    return land, labels, counts


def add_risk_distribution_chart(slide, data, x, y, w, h):
    _, labels, counts = risk_stats(data)
    chart_data = ChartData()
    chart_data.categories = labels
    chart_data.add_series("Land grids", counts)
    chart = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, inch(x), inch(y), inch(w), inch(h), chart_data).chart
    chart.has_legend = False
    chart.chart_title.has_text_frame = True
    chart.chart_title.text_frame.text = "315 analyzable land grids · risk score distribution"
    chart.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(12)
    chart.chart_title.text_frame.paragraphs[0].runs[0].font.name = FONT_BODY
    chart.value_axis.minimum_scale = 0
    chart.value_axis.maximum_scale = max(counts) + 15
    chart.value_axis.major_unit = 20
    chart.value_axis.has_major_gridlines = True
    chart.value_axis.tick_labels.font.size = Pt(9)
    chart.value_axis.tick_labels.font.name = FONT_DATA
    chart.category_axis.tick_labels.font.size = Pt(9)
    chart.category_axis.tick_labels.font.name = FONT_DATA
    chart.category_axis.tick_labels.font.color.rgb = MUTED
    chart.value_axis.tick_labels.font.color.rgb = MUTED
    plot = chart.plots[0]
    plot.vary_by_categories = True
    for point, color in zip(plot.series[0].points, [PALE_BLUE, PALE_BLUE, PALE_GREEN, PALE_GREEN, ORANGE, ORANGE, CORAL, CORAL]):
        point.format.fill.solid()
        point.format.fill.fore_color.rgb = color
        point.format.line.color.rgb = WHITE
    return chart


def add_contribution_chart(slide, x, y, w, h):
    chart_data = ChartData()
    chart_data.categories = ["Hazard", "Exposure", "Vulnerability", "Adaptive gap"]
    chart_data.add_series("Weighted contribution points", [33.6, 25.0, 20.0, 11.6])
    chart = slide.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, inch(x), inch(y), inch(w), inch(h), chart_data).chart
    chart.has_legend = False
    chart.value_axis.minimum_scale = 0
    chart.value_axis.maximum_scale = 40
    chart.value_axis.major_unit = 10
    chart.value_axis.has_major_gridlines = True
    chart.value_axis.tick_labels.font.size = Pt(9)
    chart.value_axis.tick_labels.font.name = FONT_DATA
    chart.category_axis.tick_labels.font.size = Pt(11)
    chart.category_axis.tick_labels.font.name = FONT_BODY
    chart.category_axis.tick_labels.font.color.rgb = INK
    chart.value_axis.tick_labels.font.color.rgb = MUTED
    plot = chart.plots[0]
    for point, color in zip(plot.series[0].points, [CORAL, ORANGE, PURPLE, GREEN]):
        point.format.fill.solid()
        point.format.fill.fore_color.rgb = color
        point.format.line.color.rgb = WHITE
    return chart


def add_sdg_card(slide, x, y, code, title, body, accent):
    add_card(slide, x, y, 2.72, 1.18, title, body, accent=accent, fill=WHITE, title_size=15, body_size=12.5, icon=code)


def build_deck():
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    assets = copy_and_crop_assets()
    assets["heatmap"] = make_heatmap_asset(data)
    prs = Presentation()
    prs.slide_width = inch(W)
    prs.slide_height = inch(H)
    blank = prs.slide_layouts[6]
    slides = []

    def new(section, page, dark=False):
        s = prs.slides.add_slide(blank)
        add_header(s, section, page, dark=dark)
        slides.append(s)
        return s

    # 1 Cover
    s = new("Opening", 1, dark=True)
    add_picture(s, assets["heatmap"], 7.00, 1.25, 5.78, 5.38)
    add_text(s, "PUBLIC DATA  ·  TRACEABLE EVIDENCE  ·  GROUNDED AI  ·  ACTION INTELLIGENCE", 0.72, 1.12, 5.8, 0.22, size=10, color=RGBColor(173, 229, 194), font=FONT_DATA, margin=0)
    add_text(s, "HeatSafe 2030", 0.68, 1.63, 6.0, 0.68, size=37, color=WHITE, bold=True, margin=0)
    add_text(s, "城市高温韧性诊断与行动决策平台", 0.72, 2.47, 5.8, 0.5, size=27, color=CORAL, bold=True, margin=0)
    add_text(s, "看见热风险，行动有依据。", 0.72, 3.28, 5.9, 0.48, size=25, color=WHITE, bold=True, margin=0)
    add_text(s, "面向城市高温韧性的 AI 风险诊断与行动决策平台", 0.74, 3.94, 5.8, 0.5, size=18, color=RGBColor(205, 216, 226), margin=0)
    add_pill(s, "2026 联合国数据马拉松中国赛", 0.73, 5.26, 2.48, fill=RGBColor(31, 57, 79), color=WHITE, size=10.5)
    add_text(s, "杭州分析区域 · 250 m grid · REAL DATA", 0.75, 6.34, 4.8, 0.2, size=10.5, color=RGBColor(179, 194, 207), font=FONT_DATA, margin=0)
    set_notes(s, "中文讲解：HeatSafe 2030 把公开空间数据转化为从风险识别到行动优先级的可追溯决策链。\nEnglish key expression: See the heat risk. Act on evidence.")

    # 2 Problem
    s = new("Problem", 2)
    add_title(s, "01 · Why this matters", "为什么高温治理不能只看温度", "相同的热环境，不同区域会形成完全不同的治理优先级。")
    add_text(s, "高温风险 = 热环境 × 谁暴露其中 × 谁更脆弱 × 区域能否缓解", 0.78, 2.28, 11.7, 0.58, size=24, color=NAVY, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, fill=PALE_CORAL, line=None, radius=True)
    labels = [("H", "Hazard", "热危险度\nLST / temporal heat", CORAL), ("E", "Exposure", "人口暴露\nPopulation", ORANGE), ("V", "Vulnerability", "脆弱人群\n65+ / 0–14", PURPLE), ("A", "Adaptive capacity", "适应能力\nGreen fraction proxy", GREEN)]
    for i, (code, title, body, accent) in enumerate(labels):
        x = 0.78 + i * 3.05
        add_card(s, x, 3.28, 2.72, 1.55, title, body, accent=accent, fill=WHITE, title_size=17, body_size=14.5, icon=code)
    add_text(s, "这是一种治理逻辑表达，不是新的数学公式。", 0.8, 5.30, 6.8, 0.28, size=16, color=MUTED, italic=True, margin=0)
    add_pill(s, "SDG 3 · 健康", 8.06, 5.20, 1.35, fill=PALE_GREEN, color=GREEN, size=10)
    add_pill(s, "SDG 10 · 公平", 9.54, 5.20, 1.35, fill=PALE_CORAL, color=CORAL, size=10)
    add_pill(s, "SDG 11 · 城市", 11.02, 5.20, 1.35, fill=PALE_GREEN, color=GREEN, size=10)
    add_text(s, "治理者真正需要知道：哪里最急、为什么高、先做什么、依据是什么。", 0.8, 6.10, 11.4, 0.36, size=20, color=NAVY, bold=True, align=PP_ALIGN.CENTER, margin=0)
    set_notes(s, "中文讲解：极端高温风险并不只由温度决定。人口暴露、脆弱人群和适应能力决定了不同区域的治理优先级。\nEnglish key expression: Heat risk is multi-factorial, not a temperature-only problem.")

    # 3 What we built
    s = new("Solution", 3)
    add_title(s, "02 · What we built", "从风险地图到治理行动", "HeatSafe 把数据、诊断、Agent 和行动建议串成一条证据链。")
    steps = [("PUBLIC DATA", "公开数据", PALE_BLUE, BLUE_GRAY), ("250 m GRID", "空间单元", PALE_BLUE, BLUE_GRAY), ("H / E / V / A", "风险诊断", PALE_CORAL, CORAL), ("PRIORITY", "热点排序", PALE_CORAL, ORANGE), ("AGENT", "解释与比较", PALE_BLUE, BLUE_GRAY), ("ACTION", "行动优先级", PALE_GREEN, GREEN), ("EVIDENCE", "可追溯依据", PALE_GREEN, GREEN)]
    x = 0.65
    for i, (top, bottom, fill, accent) in enumerate(steps):
        add_card(s, x, 2.25, 1.55, 1.45, top, bottom, accent=accent, fill=fill, title_size=12.5, body_size=13, icon=str(i + 1))
        if i < len(steps) - 1:
            add_arrow(s, x + 1.62, 2.78, 0.28, color=CORAL)
        x += 1.78
    add_text(s, "传统风险地图停在：哪里有问题？", 0.85, 4.55, 4.7, 0.34, size=20, color=MUTED, bold=True, align=PP_ALIGN.CENTER, fill=WHITE, line=LINE, radius=True, valign=MSO_ANCHOR.MIDDLE)
    add_text(s, "HeatSafe 继续回答：WHY  ·  WHAT FIRST  ·  WHAT ACTION", 6.15, 4.55, 6.35, 0.34, size=20, color=NAVY, bold=True, align=PP_ALIGN.CENTER, fill=PALE_CORAL, line=None, radius=True, valign=MSO_ANCHOR.MIDDLE)
    add_text(s, "数据 → 诊断 → 解释 → 优先级 → 行动 → 证据", 1.1, 5.90, 11.1, 0.42, size=26, color=CORAL, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
    set_notes(s, "中文讲解：HeatSafe 的产品价值不是再做一张热力图，而是把风险识别推进到可追溯的行动优先级。\nEnglish key expression: From data to diagnosis, priority, action, and evidence.")

    # 4 Data
    s = new("Data", 4)
    add_title(s, "03 · Public data", "公开数据构成可信基础", "每个结果都能追溯到来源、处理规则、Evidence ID 与能力边界。")
    rows = [
        ("WorldPop 2026", "人口与年龄结构", "population · 65+ · 0–14", CORAL),
        ("Landsat 9", "地表温度", "LST · thermal", ORANGE),
        ("Sentinel-2", "NDVI / 绿地 / 水域", "10 m optical", GREEN),
        ("ERA5-Land", "时间热强度背景", "temporal context", CORAL),
        ("WHO / UN-Habitat", "行动类别 guidance", "public governance guidance", GREEN),
    ]
    headers = [("SOURCE", 0.82), ("ROLE", 3.33), ("HEATSAFE COMPONENT", 6.05), ("PROVENANCE", 10.16)]
    for label, xh in headers:
        add_text(s, label, xh, 2.05, 2.2, 0.22, size=9.5, color=MUTED, font=FONT_DATA, margin=0)
    for i, (source, role, comp, accent) in enumerate(rows):
        y = 2.43 + i * 0.72
        add_text(s, source, 0.82, y, 2.3, 0.42, size=17, color=NAVY, bold=True, margin=0)
        add_text(s, role, 3.33, y, 2.45, 0.42, size=16, color=accent, bold=True, margin=0)
        add_text(s, comp, 6.05, y, 3.75, 0.42, size=15, color=MUTED, font=FONT_DATA, margin=0)
        add_pill(s, "TRACEABLE", 10.20, y + 0.03, 1.22, fill=PALE_GREEN, color=GREEN, size=9.5)
        add_line(s, 0.82, y + 0.56, 12.45, y + 0.56, LINE, 0.7)
    add_text(s, "REAL PUBLIC DATA", 0.84, 6.20, 2.9, 0.35, size=20, color=GREEN, bold=True, font=FONT_DATA, margin=0)
    add_text(s, "Artifact hash  ·  reproducibility  ·  Evidence Ledger", 3.78, 6.21, 6.6, 0.30, size=16, color=NAVY, font=FONT_DATA, margin=0)
    set_notes(s, "中文讲解：我们把人口、遥感、气候背景和治理 guidance 统一到 Evidence-first 体系。\nEnglish key expression: Real public data, traceable provenance, reproducible processing.")

    # 5 AOI
    s = new("Data", 5)
    add_title(s, "04 · Spatial unit", "从公开数据构建 250 m 城市风险单元", "当前验证范围：杭州 5 km × 5 km 分析区域。")
    add_picture(s, assets["heatmap"], 0.62, 2.00, 7.20, 4.55)
    metrics = [("400", "Total grids", NAVY), ("315", "Analyzable land", GREEN), ("85", "Excluded water", BLUE_GRAY), ("244,916", "Estimated population", CORAL)]
    for i, (num, label, color) in enumerate(metrics):
        x = 8.25 + (i % 2) * 2.15
        y = 2.25 + (i // 2) * 1.55
        add_text(s, num, x, y, 1.85, 0.48, size=31 if len(num) < 6 else 25, color=color, bold=True, font=FONT_DATA, margin=0)
        add_text(s, label, x, y + 0.55, 1.9, 0.28, size=13.5, color=MUTED, margin=0)
    add_text(s, "20 × 20 grid  ·  250 m resolution  ·  water exclusion unchanged", 8.28, 5.63, 4.2, 0.45, size=15, color=NAVY, font=FONT_DATA, margin=0)
    add_text(s, "不是整个杭州的绝对风险地图，而是一个可审计的分析区域。", 8.28, 6.20, 4.18, 0.42, size=17, color=CORAL, bold=True, margin=0)
    set_notes(s, "中文讲解：我们在一个明确的杭州 5 km × 5 km 分析区域内生成 400 个 250 米格网，其中 315 个是可分析陆地。\nEnglish key expression: A bounded Hangzhou Analysis Area, not a citywide absolute-risk claim.")

    # 6 Model
    s = new("Method", 6)
    add_title(s, "05 · Transparent model", "风险不是黑箱分数", "风险分数是当前分析区域内部的相对治理优先级。")
    add_text(s, "R = 100 × [ 0.40H + 0.25E + 0.20V + 0.15(1-A) ]", 0.92, 2.18, 11.5, 0.72, size=29, color=WHITE, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, fill=NAVY, line=None, radius=True, margin=0)
    components = [("H", "Hazard", "LST + temporal severity", CORAL), ("E", "Exposure", "population exposure", ORANGE), ("V", "Vulnerability", "65+ and 0–14", PURPLE), ("A", "Adaptive capacity", "green fraction proxy", GREEN)]
    for i, (code, title, body, color) in enumerate(components):
        add_card(s, 0.92 + i * 3.02, 3.35, 2.73, 1.12, title, body, accent=color, fill=WHITE, title_size=17, body_size=13.5, icon=code)
    add_pill(s, "RELATIVE WITHIN ANALYSIS AREA", 0.95, 5.15, 2.85, fill=PALE_BLUE, color=NAVY, size=10)
    add_pill(s, "PRELIMINARY HEURISTIC", 4.10, 5.15, 2.65, fill=PALE_CORAL, color=CORAL, size=10)
    add_pill(s, "WATER EXCLUSION RULE", 7.05, 5.15, 2.45, fill=PALE_BLUE, color=BLUE_GRAY, size=10)
    add_text(s, "该风险分数不代表城市级绝对风险、个体健康概率或未来气候预测。", 0.96, 6.05, 11.35, 0.40, size=18, color=CORAL, bold=True, align=PP_ALIGN.CENTER, fill=PALE_CORAL, line=None, radius=True, valign=MSO_ANCHOR.MIDDLE)
    set_notes(s, "中文讲解：模型公开展示四项信号和权重。风险是当前分析区域内部的相对优先级，不是死亡概率、疾病概率或未来预测。\nEnglish key expression: Relative priority within the analysis area, not an absolute health-risk probability.")

    # 7 Risk distribution
    s = new("Results", 7)
    add_title(s, "06 · Spatial risk", "空间风险不是均匀分布的", "颜色表达相对优先级，分布图展示 315 个陆地格网的真实差异。")
    add_picture(s, assets["heatmap"], 0.62, 2.00, 5.15, 4.82)
    add_risk_distribution_chart(s, data, 6.05, 2.05, 6.62, 3.62)
    add_text(s, "MEDIAN", 6.16, 5.88, 1.0, 0.16, size=9, color=MUTED, font=FONT_DATA, margin=0)
    add_text(s, "53.5", 6.16, 6.07, 1.15, 0.3, size=22, color=NAVY, bold=True, font=FONT_DATA, margin=0)
    add_text(s, "P90", 8.15, 5.88, 0.7, 0.16, size=9, color=MUTED, font=FONT_DATA, margin=0)
    add_text(s, "77.5", 8.15, 6.07, 1.15, 0.3, size=22, color=ORANGE, bold=True, font=FONT_DATA, margin=0)
    add_text(s, "TOP-1", 10.10, 5.88, 0.8, 0.16, size=9, color=MUTED, font=FONT_DATA, margin=0)
    add_text(s, "90.2", 10.10, 6.07, 1.15, 0.3, size=22, color=CORAL, bold=True, font=FONT_DATA, margin=0)
    add_text(s, "M4B-R-5EEC8B7710-G-R16-C13  ·  percentile 100.0%  ·  population 1,589  ·  median LST 51.2°C", 6.16, 6.52, 6.25, 0.25, size=11.5, color=MUTED, font=FONT_DATA, margin=0)
    set_notes(s, "中文讲解：风险地图现在有可见的空间梯度。315 个陆地格网的中位数约 53.5，P90 为 77.5，最高值为 90.2。\nEnglish key expression: Darker cells indicate higher relative priority within the current analysis area.")

    # 8 selected grid
    s = new("Results", 8)
    add_title(s, "07 · Selected grid", "可分解，因此可解释", "Top-1 格网的总分、上下文指标与加权贡献可以被逐项检查。")
    add_contribution_chart(s, 0.68, 2.10, 6.05, 3.72)
    add_text(s, "TOP-1 GRID", 7.22, 2.08, 1.5, 0.18, size=9, color=MUTED, font=FONT_DATA, margin=0)
    add_text(s, "M4B-R-5EEC8B7710-G-R16-C13", 7.22, 2.34, 5.25, 0.3, size=12, color=NAVY, bold=True, font=FONT_DATA, margin=0)
    mini = [("Risk", "90.2", CORAL), ("Population", "1,589", NAVY), ("Median LST", "51.2°C", ORANGE), ("Green fraction", "22.6%", GREEN), ("Older adults 65+", "15.8%", PURPLE), ("Children 0–14", "10.6%", BLUE_GRAY)]
    for i, (label, value, color) in enumerate(mini):
        x = 7.22 + (i % 2) * 2.62
        y = 2.95 + (i // 2) * 0.82
        add_text(s, label, x, y, 2.2, 0.16, size=10, color=MUTED, margin=0)
        add_text(s, value, x, y + 0.18, 2.2, 0.28, size=20, color=color, bold=True, font=FONT_DATA, margin=0)
    add_text(s, "最大加权贡献项 ≠ 因果驱动", 0.72, 6.10, 5.95, 0.42, size=20, color=CORAL, bold=True, align=PP_ALIGN.CENTER, fill=PALE_CORAL, line=None, radius=True, valign=MSO_ANCHOR.MIDDLE)
    add_text(s, "Hazard 贡献最高，说明模型中该项权重贡献最大；不代表因果关系。", 7.22, 5.82, 5.25, 0.62, size=16, color=NAVY, margin=0)
    set_notes(s, "中文讲解：Top-1 格网不是黑箱。Hazard 贡献 33.6 分最高，但这是模型结构中的最大加权贡献项，不是因果驱动。\nEnglish key expression: The largest weighted contribution is not a causal driver.")

    # 9 Agent
    s = new("Agent", 9)
    add_title(s, "08 · Grounded Agent", "为什么它是真正的 AI Agent", "大模型负责理解和规划；事实、数字、优先级和边界由工具与 Evidence 约束。")
    stages = [("USER INTENT", "自然语言问题", PALE_BLUE, BLUE_GRAY), ("GLM PLANNING", "选择工具与参数", PALE_CORAL, CORAL), ("PUBLIC TOOLS", "Inspect · Query · Compare · Explain · Action", PALE_BLUE, BLUE_GRAY), ("EVIDENCE", "metric · value · grid_id", PALE_GREEN, GREEN), ("VALIDATED ANSWER", "确定性渲染", PALE_GREEN, GREEN)]
    x = 0.68
    for i, (t, b, fill, accent) in enumerate(stages):
        add_card(s, x, 2.08, 2.23, 1.32, t, b, accent=accent, fill=fill, title_size=11.5, body_size=12.8, icon=str(i + 1))
        if i < 4: add_arrow(s, x + 2.27, 2.55, 0.28)
        x += 2.52
    add_picture(s, assets["agent"], 0.72, 3.65, 4.05, 3.12)
    add_text(s, "真实问题", 5.20, 3.90, 1.1, 0.2, size=10, color=MUTED, font=FONT_DATA, margin=0)
    add_text(s, "把当前格网和风险排名第二的格网比较一下。", 5.20, 4.22, 6.78, 0.48, size=19, color=NAVY, bold=True, fill=WHITE, line=LINE, radius=True, margin=0.14)
    add_text(s, "selected grid + rank-2 hotspot → compare_grids → grounded differences", 5.20, 4.92, 6.78, 0.35, size=14, color=GREEN, font=FONT_DATA, margin=0)
    add_text(s, "8 public tools  ·  Evidence Ledger  ·  Semantic Contract  ·  Strict Validator", 5.20, 5.72, 6.78, 0.36, size=16, color=MUTED, font=FONT_DATA, margin=0)
    set_notes(s, "中文讲解：Agent 不是预先写好的文本。它解析当前格网与第二名热点，调用比较工具，再把差异绑定到 Evidence。\nEnglish key expression: The Agent resolves intent, calls public tools, and binds every reported difference to Evidence.")

    # 10 Actions
    s = new("Action", 10)
    add_title(s, "09 · Action intelligence", "从诊断走向行动", "本地 Evidence 决定优先级，WHO / UN-Habitat guidance 支持行动类别。")
    add_picture(s, assets["actions"], 0.68, 2.00, 4.30, 4.72)
    actions = [("PRIORITY 1", "热暴露缓解", "33.6 pts", "Hazard contribution", CORAL, PALE_CORAL), ("PRIORITY 2", "人口暴露管理", "25.0 pts", "Exposure contribution", ORANGE, WHITE), ("PRIORITY 3", "脆弱人群保护", "20.0 pts", "Vulnerability contribution", PURPLE, WHITE)]
    for i, (rank, title, pts, signal, accent, fill) in enumerate(actions):
        y = 2.08 + i * 1.18
        add_card(s, 5.35, y, 7.10, 0.92, title, signal, accent=accent, fill=fill, title_size=18, body_size=12.5, icon=str(i + 1))
        add_text(s, pts, 11.45, y + 0.25, 0.75, 0.22, size=17, color=accent, font=FONT_DATA, bold=True, align=PP_ALIGN.RIGHT, margin=0)
    add_text(s, "每张卡片都保留：Recommendation · Why · Evidence · Guidance · Limitation", 5.38, 5.90, 6.95, 0.36, size=15.5, color=NAVY, font=FONT_DATA, margin=0)
    add_text(s, "33.6 pts 解释为什么排第一，不代表实施后风险下降 33.6 分。", 5.38, 6.35, 6.95, 0.38, size=17, color=CORAL, bold=True, fill=PALE_CORAL, line=None, radius=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.04)
    set_notes(s, "中文讲解：行动类别来自冻结的治理目录，优先级由 H/E/V/A 贡献分确定。33.6 分是排序依据，不是干预后的风险降幅。\nEnglish key expression: The catalog defines action families; contribution points determine priority, not predicted benefit.")

    # 11 Trust
    s = new("Trust", 11)
    add_title(s, "10 · Trust boundary", "可信 AI 的能力，也包括知道什么时候不能回答", "HeatSafe 只输出 Evidence 支持的数字、判断和行动方向。")
    add_card(s, 0.76, 2.05, 5.72, 2.38, "系统可以回答", "风险排序\n风险解释\n区域比较\n条件查询\n行动优先级\nEvidence 引用", accent=GREEN, fill=PALE_GREEN, title_size=22, body_size=17, icon="✓")
    add_card(s, 6.86, 2.05, 5.72, 2.38, "系统主动拒绝", "干预后风险下降多少\n死亡概率 / 个体健康概率\n未经验证 ROI\n无数据未来预测\n无证据因果结论", accent=CORAL, fill=PALE_CORAL, title_size=22, body_size=17, icon="×")
    add_text(s, "“这些措施能让风险下降多少？”", 0.88, 4.88, 5.25, 0.44, size=20, color=NAVY, bold=True, fill=WHITE, line=LINE, radius=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0)
    add_text(s, "当前 Evidence 不支持可靠预测干预后的风险降幅，因此不输出未经验证的数值。", 6.90, 4.88, 5.58, 0.44, size=16.5, color=CORAL, bold=True, fill=PALE_CORAL, line=None, radius=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.04)
    trust = [("PUBLIC DATA", BLUE_GRAY), ("GROUNDED EVIDENCE", GREEN), ("DETERMINISTIC GUARD", ORANGE), ("STRICT VALIDATION", CORAL)]
    for i, (label, color) in enumerate(trust):
        add_card(s, 0.88 + i * 3.05, 5.90, 2.76, 0.66, label, "", accent=color, fill=WHITE, title_size=12, body_size=1, icon=str(i + 1))
    set_notes(s, "中文讲解：可信 AI 的差异点不只是会回答，也包括拒绝编造。系统不能根据当前 Evidence 可靠预测干预后的风险降幅。\nEnglish key expression: HeatSafe knows what the Evidence supports, and refuses to invent an intervention-effect number.")

    # 12 Impact
    s = new("Impact", 12, dark=True)
    add_text(s, "11 · SDG IMPACT & SCALABILITY", 0.76, 0.90, 6.2, 0.20, size=10, color=RGBColor(173, 229, 194), font=FONT_DATA, margin=0)
    add_text(s, "从一个分析区域，走向可迁移的城市高温治理架构", 0.72, 1.35, 11.9, 0.68, size=31, color=WHITE, bold=True, margin=0)
    add_text(s, "HeatSafe 连接气候风险、健康保护、城市韧性与可持续治理。", 0.74, 2.18, 10.3, 0.35, size=18, color=RGBColor(205, 216, 226), margin=0)
    sdgs = [("3", "Good Health", "重点保护高温敏感人群", GREEN), ("10", "Reduced Inequalities", "识别暴露与脆弱差异", CORAL), ("11", "Sustainable Cities", "支持韧性城市治理", ORANGE), ("13", "Climate Action", "面向适应决策", GREEN)]
    for i, (code, title, body, color) in enumerate(sdgs):
        add_card(s, 0.78 + i * 3.05, 2.92, 2.72, 1.35, f"SDG {code}  ·  {title}", body, accent=color, fill=RGBColor(21, 42, 61), title_size=14, body_size=13.5, body_color=RGBColor(205, 216, 226), title_color=WHITE, icon=code)
    path = [("CHANGE AOI", "替换分析区域"), ("LOCAL DATA", "接入本地公开数据"), ("H / E / V / A", "生成风险诊断"), ("AGENT", "保留 Evidence 约束"), ("ACTION", "扩展地方 guidance")]
    x = 0.82
    for i, (a, b) in enumerate(path):
        add_card(s, x, 4.85, 2.15, 0.92, a, b, accent=GREEN if i == 4 else BLUE_GRAY, fill=RGBColor(21, 42, 61), title_size=12, body_size=11.5, body_color=RGBColor(205, 216, 226), title_color=WHITE, icon=str(i + 1))
        if i < 4: add_arrow(s, x + 2.17, 5.13, 0.25, color=CORAL)
        x += 2.47
    add_text(s, "HeatSafe 2030", 0.78, 6.45, 3.2, 0.32, size=21, color=WHITE, bold=True, margin=0)
    add_text(s, "看见热风险，行动有依据。  ·  See the heat risk. Act on evidence.", 4.20, 6.48, 8.2, 0.27, size=16, color=CORAL, bold=True, font=FONT_DATA, margin=0)
    set_notes(s, "中文讲解：我们展示的是迁移路径，而不是声称已经验证全国或全球城市。\nEnglish key expression: The architecture has a migration path from one bounded analysis area to more cities.")

    # Appendix A1
    s = new("Appendix", 13)
    add_title(s, "Appendix A1 · Data", "数据源、时间与处理口径", "主讲页的来源细节和可复核信息。", title_size=28)
    details = [
        ("WorldPop", "2026", "population, 65+, 0–14", "Local manual raster / population conservation"),
        ("Landsat 9 C2 L2", "2026-07-31", "median LST", "100 m thermal aggregated to 250 m"),
        ("Sentinel-2 L2A", "2026-07-31", "NDVI, green fraction, water", "10 m optical aggregated to 250 m"),
        ("ERA5-Land", "2026-07-31 03:00 UTC", "temporal severity", "shared temporal context"),
        ("WHO / UN-Habitat", "public guidance", "action category provenance", "URLs retained in project records"),
    ]
    for j, (a, b, c, d) in enumerate([( "SOURCE", "TIME / VERSION", "ROLE", "PROCESSING / PROVENANCE" )] + details):
        y = 1.98 + j * 0.78
        if j == 0:
            add_text(s, a, 0.80, y, 2.3, 0.2, size=9, color=MUTED, font=FONT_DATA, margin=0)
            add_text(s, b, 3.28, y, 2.1, 0.2, size=9, color=MUTED, font=FONT_DATA, margin=0)
            add_text(s, c, 5.60, y, 2.6, 0.2, size=9, color=MUTED, font=FONT_DATA, margin=0)
            add_text(s, d, 8.45, y, 3.8, 0.2, size=9, color=MUTED, font=FONT_DATA, margin=0)
        else:
            add_text(s, a, 0.80, y, 2.3, 0.38, size=16, color=NAVY, bold=True, margin=0)
            add_text(s, b, 3.28, y, 2.1, 0.38, size=14, color=CORAL, font=FONT_DATA, margin=0)
            add_text(s, c, 5.60, y, 2.6, 0.38, size=14, color=MUTED, margin=0)
            add_text(s, d, 8.45, y, 3.8, 0.38, size=13.5, color=MUTED, margin=0)
            add_line(s, 0.80, y + 0.53, 12.45, y + 0.53, LINE, 0.7)
    add_text(s, "Frozen science artifacts remain unchanged; hashes are reported in Appendix A5.", 0.82, 6.25, 10.8, 0.32, size=16, color=GREEN, bold=True, margin=0)
    set_notes(s, "Appendix reference: cite the public data sources and processing resolution if a judge asks for reproducibility details.")

    # Appendix A2
    s = new("Appendix", 14)
    add_title(s, "Appendix A2 · Method", "H / E / V / A 公式与边界", "科学口径保持与冻结分析结果一致。", title_size=28)
    add_text(s, "R = 100 × [ 0.40H + 0.25E + 0.20V + 0.15(1-A) ]", 0.95, 1.95, 11.5, 0.64, size=27, color=WHITE, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, fill=NAVY, line=None, radius=True, margin=0)
    method_rows = [("H", "hazard", "spatial heat + temporal severity", CORAL), ("E", "exposure", "population exposure", ORANGE), ("V", "vulnerability", "age structure / vulnerable share", PURPLE), ("A", "adaptive capacity", "green fraction proxy", GREEN)]
    for i, (code, name, detail, color) in enumerate(method_rows):
        y = 2.95 + i * 0.62
        add_text(s, code, 1.00, y, 0.38, 0.35, size=19, color=color, bold=True, font=FONT_DATA, margin=0)
        add_text(s, name, 1.60, y, 2.0, 0.35, size=17, color=NAVY, bold=True, margin=0)
        add_text(s, detail, 4.20, y, 5.7, 0.35, size=16, color=MUTED, margin=0)
    add_card(s, 0.95, 5.55, 5.65, 0.85, "Scope", "RELATIVE_WITHIN_DEMO_AOI · current analysis area", accent=BLUE_GRAY, fill=PALE_BLUE, title_size=16, body_size=13, icon="S")
    add_card(s, 6.78, 5.55, 5.65, 0.85, "Water rule", "NON_URBAN_WATER excluded from visual risk ranking", accent=BLUE_GRAY, fill=PALE_BLUE, title_size=16, body_size=13, icon="W")
    add_text(s, "No citywide absolute risk · no mortality probability · no individual health probability · no future scenario score", 0.96, 6.70, 11.4, 0.25, size=13.5, color=CORAL, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
    set_notes(s, "Appendix reference: the displayed formula is the existing frozen risk formula; no new weighting or threshold is introduced by this deck.")

    # Appendix A3
    s = new("Appendix", 15)
    add_title(s, "Appendix A3 · Architecture", "Evidence Ledger + public tools + deterministic rendering", "Agent interaction is flexible; user-visible facts remain constrained.", title_size=28)
    chain = [("GLM", "intent + planning", PALE_CORAL, CORAL), ("8 TOOLS", "inspect · query · compare · explain · action", PALE_BLUE, BLUE_GRAY), ("LEDGER", "metric · value · grid_id", PALE_GREEN, GREEN), ("CONTRACT", "semantic completeness", PALE_BLUE, BLUE_GRAY), ("RENDERER", "grounded output", PALE_GREEN, GREEN), ("VALIDATOR", "fail closed", PALE_CORAL, CORAL)]
    x = 0.65
    for i, (a, b, fill, accent) in enumerate(chain):
        add_card(s, x, 2.14, 1.86, 1.35, a, b, accent=accent, fill=fill, title_size=13, body_size=11.8, icon=str(i + 1))
        if i < len(chain) - 1: add_arrow(s, x + 1.88, 2.60, 0.23)
        x += 2.10
    add_text(s, "Public tools", 0.78, 4.20, 1.7, 0.24, size=11, color=MUTED, font=FONT_DATA, margin=0)
    tools = ["get_demo_summary", "inspect_grid", "list_hotspots", "compare_grids", "query_grids", "explain_risk", "get_methodology", "recommend_actions"]
    for i, tool in enumerate(tools):
        add_pill(s, tool, 0.78 + (i % 4) * 3.05, 4.63 + (i // 4) * 0.58, 2.55, fill=WHITE, color=NAVY, size=10)
    add_text(s, "LLM 负责交互组织；关键事实、数字、行动优先级和能力边界不由 LLM 自由生成。", 0.80, 6.18, 11.75, 0.40, size=17, color=NAVY, bold=True, align=PP_ALIGN.CENTER, fill=PALE_GREEN, line=None, radius=True, valign=MSO_ANCHOR.MIDDLE)
    set_notes(s, "Appendix reference: use this page when judges ask how the Agent stays grounded and what the eighth public tool does.")

    # Appendix A4
    s = new("Appendix", 16)
    add_title(s, "Appendix A4 · Product evidence", "热点、比较与行动请求示例", "主讲页使用的真实产品路径和关键证据。", title_size=28)
    add_picture(s, assets["selected"], 0.70, 2.00, 3.70, 4.55)
    add_picture(s, assets["agent"], 4.80, 2.00, 3.72, 4.55)
    add_picture(s, assets["actions"], 8.90, 2.00, 3.72, 4.55)
    add_pill(s, "SELECTED GRID", 1.58, 6.67, 1.92, fill=PALE_BLUE, color=NAVY, size=9.5)
    add_pill(s, "COMPARE", 6.08, 6.67, 1.25, fill=PALE_CORAL, color=CORAL, size=9.5)
    add_pill(s, "ACTION CARDS", 9.80, 6.67, 1.95, fill=PALE_GREEN, color=GREEN, size=9.5)
    set_notes(s, "Appendix reference: screenshots are evidence of the product path; they do not replace the live product or the underlying data.")

    # Appendix A5
    s = new("Appendix", 17)
    add_title(s, "Appendix A5 · Engineering verification", "稳定性、可回归、科学文件未改变", "这些数字代表工程验证，不代表科学模型准确率。", title_size=28)
    checks = [("Backend tests", "425/425", GREEN), ("Frontend tests", "32/32", GREEN), ("Offline Agent eval", "50/50", GREEN), ("Science hashes", "unchanged", GREEN), ("Secret audit", "PASS", GREEN), ("M5B.6 holdout", "12/18", CORAL)]
    for i, (label, value, color) in enumerate(checks):
        x = 0.80 + (i % 3) * 4.10
        y = 2.05 + (i // 3) * 1.55
        add_card(s, x, y, 3.70, 1.08, label, value, accent=color, fill=WHITE, title_size=15, body_size=23, body_color=color, icon=str(i + 1))
    add_text(s, "Engineering verification ≠ model accuracy", 0.85, 5.54, 5.7, 0.36, size=19, color=NAVY, bold=True, margin=0)
    add_text(s, "M5B.6 unseen holdout = 12/18 原样保留；没有为了 PPT 重新跑或优化 benchmark。", 0.85, 6.10, 11.3, 0.42, size=16, color=CORAL, bold=True, fill=PALE_CORAL, line=None, radius=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0.05)
    set_notes(s, "Appendix reference: disclose the historical 12/18 honestly if asked; it is an Agent planning generalization boundary, not a risk-model accuracy score.")

    # Appendix A6
    s = new("Appendix", 18)
    add_title(s, "Appendix A6 · Known limitations", "可信度来自边界清晰", "当前作品的能力边界与下一步扩展条件。", title_size=28)
    limitations = [
        "当前风险口径：RELATIVE_WITHIN_DEMO_AOI（当前杭州分析区域内部）",
        "模型状态：PRELIMINARY_HEURISTIC",
        "不预测干预后风险下降幅度，不做未来情景数值模拟",
        "不输出死亡概率、个体健康概率或城市级绝对风险",
        "当前不做预算优化、成本估算、精确设施选址",
        "M5B.6 unseen holdout = 12/18，作为历史泛化边界保留",
    ]
    for i, item in enumerate(limitations):
        y = 2.02 + i * 0.62
        add_text(s, "•", 0.93, y, 0.22, 0.26, size=19, color=CORAL, bold=True, margin=0)
        add_text(s, item, 1.30, y, 10.9, 0.30, size=17, color=NAVY if i < 5 else CORAL, bold=i == 5, margin=0)
        add_line(s, 1.30, y + 0.42, 12.25, y + 0.42, LINE, 0.7)
    add_text(s, "这些边界不会削弱作品，反而使每个建议都可追溯、可审计、可负责。", 0.98, 6.32, 11.3, 0.40, size=19, color=GREEN, bold=True, align=PP_ALIGN.CENTER, fill=PALE_GREEN, line=None, radius=True, valign=MSO_ANCHOR.MIDDLE)
    set_notes(s, "Appendix reference: use this page to answer scope questions precisely and keep the competition claim credible.")

    # Core properties and save.
    prs.core_properties.title = "HeatSafe 2030 · UN Data Marathon China competition deck"
    prs.core_properties.subject = "Grounded urban heat action intelligence"
    prs.core_properties.author = "HeatSafe 2030 Team"
    prs.core_properties.comments = "Generated with scripts/build_competition_ppt.py; editable PowerPoint shapes and charts."
    prs.save(OUT)
    print(f"WROTE {OUT}")
    print(f"SLIDES {len(prs.slides)}")
    print(f"ASSETS {ASSETS}")


if __name__ == "__main__":
    build_deck()
