#!/usr/bin/env python3
"""Build the HeatSafe 2030 Championship Deck V2 (12 main + 6 appendix).

The deck is rebuilt from frozen project data, verified branding assets and real
product screenshots. It does not mutate science, Agent or application files.
"""

from __future__ import annotations

import hashlib
import json
import math
import shutil
from pathlib import Path

from PIL import Image, ImageOps
from pptx import Presentation
from pptx.chart.data import ChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

import build_competition_ppt as base


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
DATA_PATH = ROOT / "data/processed/analysis/heatsafe_demo_v1_2026.json"
IDENTITY = REPORTS / "ppt_assets/competition_identity_v1"
OFFICIAL = REPORTS / "ppt_assets/official_branding"
SCREENSHOTS = REPORTS / "screenshots"
WORK_ASSETS = REPORTS / "ppt_assets/championship_v2"
OUT = REPORTS / "HeatSafe2030_UN_Data_Marathon_CN_CHAMPIONSHIP_V2.pptx"

W, H = 13.333, 7.5
NAVY = RGBColor(7, 22, 42)
NAVY_2 = RGBColor(16, 42, 67)
CORAL = RGBColor(232, 83, 63)
ORANGE = RGBColor(242, 157, 56)
GREEN = RGBColor(39, 174, 96)
WATER = RGBColor(132, 150, 170)
LIGHT = RGBColor(245, 247, 249)
WHITE = RGBColor(255, 255, 255)
INK = RGBColor(21, 37, 56)
MUTED = RGBColor(90, 108, 126)
LINE = RGBColor(215, 224, 234)
PALE_CORAL = RGBColor(255, 241, 237)
PALE_GREEN = RGBColor(232, 247, 239)
PALE_BLUE = RGBColor(232, 239, 246)
FONT = "Microsoft YaHei"
FONT_DATA = "Arial"

base.FONT_BODY = FONT
base.FONT_DATA = FONT_DATA


def I(value: float):
    return Inches(value)


def add_bg(slide, dark: bool = False, context: str | None = None):
    mapping = {
        (False, None): IDENTITY / "04_backgrounds/background_light_01.png",
        (True, None): IDENTITY / "04_backgrounds/background_dark_01.png",
        (False, "data"): IDENTITY / "04_backgrounds/background_data_grid.png",
        (False, "map"): IDENTITY / "04_backgrounds/background_map_grid.png",
    }
    path = mapping[(dark, context)]
    slide.shapes.add_picture(str(path), 0, 0, width=I(W), height=I(H))


def add_mark_c(slide, x=0.34, y=0.20, dark=False):
    fill = CORAL if dark else NAVY
    mark = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, I(x), I(y), I(0.36), I(0.34))
    mark.fill.solid(); mark.fill.fore_color.rgb = fill; mark.line.fill.background()
    tf = mark.text_frame; tf.clear(); tf.margin_left = tf.margin_right = 0; tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = "HS"; r.font.name = FONT_DATA; r.font.size = Pt(9); r.font.bold = True; r.font.color.rgb = WHITE
    return mark


def add_mark_b(slide, x, y, scale=1.0, dark=False):
    colors = [NAVY if not dark else WHITE, NAVY if not dark else WHITE, CORAL, NAVY if not dark else WHITE]
    heights = [0.18, 0.27, 0.38, 0.23]
    for i, height in enumerate(heights):
        s = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, I(x + i * 0.10 * scale), I(y + (0.40 - height) * scale), I(0.075 * scale), I(height * scale))
        s.fill.solid(); s.fill.fore_color.rgb = colors[i]; s.line.fill.background()
    points = [(x - .01*scale, y+.20*scale), (x+.10*scale, y+.12*scale), (x+.20*scale, y+.22*scale), (x+.31*scale, y+.08*scale), (x+.41*scale, y+.13*scale)]
    for a, b in zip(points, points[1:]):
        line = slide.shapes.add_connector(1, I(a[0]), I(a[1]), I(b[0]), I(b[1]))
        line.line.color.rgb = CORAL; line.line.width = Pt(2.5 * scale)


def add_header(slide, page: int, chapter: int | None, chapter_label: str, *, dark=False, appendix=False):
    color = WHITE if dark else NAVY
    muted = RGBColor(199, 212, 224) if dark else MUTED
    add_mark_c(slide, dark=dark)
    base.add_text(slide, "热韧智行  ·  HeatSafe 2030", .82, .22, 2.9, .25, size=10.5, color=color, bold=True, margin=0)
    if appendix:
        base.add_text(slide, "APPENDIX", 10.34, .25, 1.0, .18, size=8.5, color=CORAL, font=FONT_DATA, align=PP_ALIGN.RIGHT, margin=0)
    else:
        chapters = ["BACKGROUND", "DATA & METHOD", "RISK", "ACTION", "IMPACT"]
        for idx, label in enumerate(chapters, 1):
            x = 6.04 + (idx - 1) * 1.22
            c = CORAL if idx == chapter else muted
            base.add_text(slide, f"0{idx} {label}", x, .25, 1.06, .17, size=7.7, color=c, bold=idx == chapter, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
            if idx == chapter:
                base.add_line(slide, x + .08, .55, x + .98, .55, CORAL, 2.2)
    base.add_line(slide, .35, .68, 12.98, .68, RGBColor(55, 76, 96) if dark else LINE, .7)
    base.add_line(slide, .35, 7.15, 12.98, 7.15, RGBColor(55, 76, 96) if dark else LINE, .7)
    base.add_text(slide, "2026 联合国数据马拉松中国赛", .36, 7.22, 2.8, .15, size=7.5, color=muted, margin=0)
    base.add_text(slide, f"{page:02d}  ·  {chapter_label}", 10.45, 7.22, 2.5, .15, size=7.5, color=muted, font=FONT_DATA, align=PP_ALIGN.RIGHT, margin=0)


def add_title(slide, eyebrow: str, title: str, subtitle: str | None = None, *, dark=False):
    color = WHITE if dark else NAVY
    muted = RGBColor(199, 212, 224) if dark else MUTED
    base.add_text(slide, eyebrow.upper(), .62, .92, 5.8, .18, size=9.5, color=GREEN if dark else CORAL, bold=True, font=FONT_DATA, margin=0)
    base.add_text(slide, title, .62, 1.20, 12.0, .53, size=29.5, color=color, bold=True, margin=0)
    if subtitle:
        base.add_text(slide, subtitle, .64, 1.83, 11.8, .34, size=15.5, color=muted, margin=0)


def add_number(slide, value, label, x, y, w, color=NAVY, *, dark=False, size=30):
    base.add_text(slide, str(value), x, y, w, .46, size=size, color=color, bold=True, font=FONT_DATA, margin=0)
    base.add_text(slide, label, x, y + .52, w, .24, size=11.5, color=RGBColor(199, 212, 224) if dark else MUTED, margin=0)


def add_native_card(slide, x, y, w, h, title, body="", accent=CORAL, fill=WHITE, *, dark=False, title_size=16, body_size=12.5):
    line_color = RGBColor(44, 75, 103) if dark else LINE
    card_fill = NAVY_2 if dark else fill
    base.add_text(slide, "", x, y, w, h, fill=card_fill, line=line_color, radius=True, margin=0)
    base.add_text(slide, "", x, y, .06, h, fill=accent, line=None, radius=True, margin=0)
    base.add_text(slide, title, x + .22, y + .17, w - .38, .31, size=title_size, color=WHITE if dark else NAVY, bold=True, margin=0)
    if body:
        base.add_text(slide, body, x + .22, y + .57, w - .40, h - .69, size=body_size, color=RGBColor(205, 216, 226) if dark else MUTED, margin=0)


def rgb_hex(value: float) -> RGBColor:
    stops = [(0, (255, 248, 218)), (50, (250, 194, 98)), (70, (240, 137, 55)), (85, (222, 68, 51)), (100, (119, 24, 36))]
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if value <= b:
            t = max(0, min(1, (value - a) / (b - a)))
            return RGBColor(*(round(ca[i] + t * (cb[i] - ca[i])) for i in range(3)))
    return RGBColor(*stops[-1][1])


def add_heat_grid(slide, grids, x, y, cell=.17, *, selected=True, labels=False):
    top_id = "M4B-R-5EEC8B7710-G-R16-C13"
    for grid in grids:
        gx = x + int(grid["column"]) * cell
        gy = y + int(grid["row"]) * cell
        shape = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, I(gx), I(gy), I(cell - .004), I(cell - .004))
        shape.fill.solid()
        shape.fill.fore_color.rgb = WATER if grid["analysis_status"] == "NON_URBAN_WATER" else rgb_hex(float(grid["risk_score"]))
        shape.line.color.rgb = WHITE; shape.line.width = Pt(.25)
        if selected and grid["grid_id"] == top_id:
            shape.line.color.rgb = NAVY; shape.line.width = Pt(2.2)
    if labels:
        base.add_text(slide, "0", x, y + 20 * cell + .12, .3, .17, size=8, color=MUTED, font=FONT_DATA, margin=0)
        base.add_text(slide, "100", x + 20 * cell - .4, y + 20 * cell + .12, .4, .17, size=8, color=MUTED, font=FONT_DATA, align=PP_ALIGN.RIGHT, margin=0)


def add_risk_distribution(slide, data, x, y, w, h):
    _, labels, counts = base.risk_stats(data)
    chart_data = ChartData(); chart_data.categories = labels; chart_data.add_series("陆地格网", counts)
    chart = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, I(x), I(y), I(w), I(h), chart_data).chart
    chart.has_legend = False
    chart.has_title = False
    chart.value_axis.minimum_scale = 0; chart.value_axis.maximum_scale = max(counts) + 12; chart.value_axis.major_unit = 25
    chart.value_axis.has_major_gridlines = True
    chart.value_axis.major_gridlines.format.line.color.rgb = LINE
    chart.value_axis.major_gridlines.format.line.width = Pt(.75)
    chart.value_axis.tick_labels.font.name = FONT_DATA; chart.value_axis.tick_labels.font.size = Pt(10); chart.value_axis.tick_labels.font.color.rgb = MUTED
    chart.category_axis.tick_labels.font.name = FONT_DATA; chart.category_axis.tick_labels.font.size = Pt(9); chart.category_axis.tick_labels.font.color.rgb = MUTED
    colors = [RGBColor(255,235,182), RGBColor(252,211,130), RGBColor(249,182,86), RGBColor(242,145,55), RGBColor(236,105,47), RGBColor(222,68,51), RGBColor(192,50,47), RGBColor(119,24,36)]
    series = chart.plots[0].series[0]
    for point, color in zip(series.points, colors):
        point.format.fill.solid(); point.format.fill.fore_color.rgb = color; point.format.line.color.rgb = WHITE
    return chart


def add_contribution_chart(slide, x, y, w, h):
    chart_data = ChartData(); chart_data.categories = ["Hazard", "Exposure", "Vulnerability", "Adaptive deficit"]
    chart_data.add_series("Weighted contribution points", [33.6, 25.0, 20.0, 11.6])
    chart = slide.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, I(x), I(y), I(w), I(h), chart_data).chart
    chart.has_legend = False
    chart.has_title = True
    chart.chart_title.text_frame.text = "Weighted contribution points"
    title_run = chart.chart_title.text_frame.paragraphs[0].runs[0]
    title_run.font.name = FONT_DATA
    title_run.font.size = Pt(16)
    title_run.font.bold = True
    title_run.font.color.rgb = NAVY
    chart.value_axis.minimum_scale = 0; chart.value_axis.maximum_scale = 40; chart.value_axis.major_unit = 10
    chart.value_axis.has_major_gridlines = True
    chart.value_axis.major_gridlines.format.line.color.rgb = LINE
    chart.value_axis.major_gridlines.format.line.width = Pt(.75)
    chart.value_axis.tick_labels.font.name = FONT_DATA; chart.value_axis.tick_labels.font.size = Pt(10); chart.value_axis.tick_labels.font.color.rgb = MUTED
    chart.category_axis.tick_labels.font.name = FONT; chart.category_axis.tick_labels.font.size = Pt(12); chart.category_axis.tick_labels.font.color.rgb = INK
    chart.category_axis.reverse_order = True
    series = chart.plots[0].series[0]
    for point, color in zip(series.points, [CORAL, ORANGE, GREEN, WATER]):
        point.format.fill.solid(); point.format.fill.fore_color.rgb = color; point.format.line.color.rgb = WHITE
    chart.plots[0].has_data_labels = True
    data_labels = chart.plots[0].data_labels
    data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    data_labels.number_format = "0.0"
    data_labels.font.name = FONT_DATA
    data_labels.font.size = Pt(11)
    data_labels.font.bold = True
    data_labels.font.color.rgb = NAVY
    return chart


def add_step(slide, x, y, w, title, subtitle, number, accent=CORAL, dark=False):
    fill = NAVY_2 if dark else WHITE
    line_color = RGBColor(45, 75, 102) if dark else LINE
    base.add_text(slide, "", x, y, w, .92, fill=fill, line=line_color, radius=True, margin=0)
    base.add_text(slide, number, x + .10, y + .25, .36, .36, size=11, color=WHITE, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, fill=accent, radius=True, margin=0)
    base.add_text(slide, title, x + .56, y + .12, w - .68, .36, size=10.5, color=WHITE if dark else NAVY, bold=True, font=FONT_DATA, valign=MSO_ANCHOR.MIDDLE, margin=0)
    base.add_text(slide, subtitle, x + .56, y + .57, w - .68, .19, size=9.5, color=RGBColor(200, 214, 226) if dark else MUTED, margin=0)


def add_arrow(slide, x, y, w=.28, color=CORAL):
    base.add_text(slide, "→", x, y, w, .30, size=20, color=color, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)


def prepare_product_assets():
    WORK_ASSETS.mkdir(parents=True, exist_ok=True)
    source = SCREENSHOTS / "m5d1_zh_agent_drawer.png"
    with Image.open(source).convert("RGB") as im:
        # Real product UI: selected grid, question choices and Agent identity.
        crop = im.crop((940, 225, 1420, 520))
        crop.save(WORK_ASSETS / "agent_question_context.png", quality=96)
    for source_name, target_name in [
        ("m5d2_zh_1440_priority_actions.png", "product_action_full.png"),
        ("m5d2_zh_1920_overview.png", "product_overview_full.png"),
    ]:
        shutil.copy2(SCREENSHOTS / source_name, WORK_ASSETS / target_name)


def add_logo_row(slide):
    base.add_text(slide, "", 0, 0, W, .78, fill=WHITE, line=None, margin=0)
    logos = [
        (OFFICIAL / "UNSD/processed/United_Nations_DESA_Statistics_Division_lockup_official.png", .48, .10, 3.55, .52),
        (OFFICIAL / "GlobalHub/processed/global_hub_color_on_white_official.jpg", 4.36, .12, 3.15, .45),
        (OFFICIAL / "ZhejiangLab/processed/zhejiang_lab_color_transparent_official.png", 7.82, .10, 2.10, .50),
    ]
    for path, x, y, w, h in logos:
        base.add_picture(slide, path, x, y, w, h, line=None)


def build_deck():
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    grids = data["grids"]
    stats = data["summary"]
    top = next(g for g in grids if g["grid_id"] == "M4B-R-5EEC8B7710-G-R16-C13")
    second = next(g for g in grids if g["grid_id"] == stats["top_10_hotspots"][1]["grid_id"])
    prepare_product_assets()

    prs = Presentation(); prs.slide_width = I(W); prs.slide_height = I(H)
    blank = prs.slide_layouts[6]

    def new(page, chapter, label, *, dark=False, appendix=False, context=None):
        slide = prs.slides.add_slide(blank)
        add_bg(slide, dark=dark, context=context)
        if page != 1:
            add_header(slide, page, chapter, label, dark=dark, appendix=appendix)
        return slide

    # 01 Cover
    s = prs.slides.add_slide(blank)
    add_bg(s, dark=True)
    add_logo_row(s)
    add_mark_b(s, .58, 1.15, 1.30, dark=True)
    base.add_text(s, "热韧智行", 1.20, 1.25, 2.0, .30, size=16, color=RGBColor(159,224,183), bold=True, margin=0)
    base.add_text(s, "HeatSafe 2030", .58, 2.00, 5.7, .72, size=40, color=WHITE, bold=True, margin=0)
    base.add_text(s, "看见热风险，行动有依据。", .60, 2.84, 5.6, .52, size=27, color=CORAL, bold=True, margin=0)
    base.add_text(s, "See the heat risk. Act on evidence.", .62, 3.48, 5.4, .30, size=16.5, color=RGBColor(199,212,224), margin=0)
    base.add_text(s, "面向城市极端高温韧性的\n智能风险诊断与行动决策平台", .62, 4.28, 5.35, .85, size=19.5, color=WHITE, bold=True, margin=0)
    add_heat_grid(s, grids, 8.60, 1.32, .19, selected=True)
    base.add_text(s, "REAL PUBLIC DATA", 8.60, 5.43, 1.70, .20, size=9.5, color=GREEN, bold=True, font=FONT_DATA, margin=0)
    base.add_text(s, "20 × 20 GRID  ·  250 m  ·  RELATIVE RISK", 8.60, 5.75, 3.80, .22, size=10, color=RGBColor(199,212,224), font=FONT_DATA, margin=0)
    base.add_text(s, "2026 联合国数据马拉松中国赛", .62, 6.68, 4.0, .24, size=13.5, color=RGBColor(199,212,224), margin=0)
    base.set_notes(s, "讲解：热韧智行团队带来的 HeatSafe 2030，把真实公开数据转化为从风险识别、解释到行动优先级的可追溯决策链。\nEnglish key expression: See the heat risk. Act on evidence.")

    # 02 Background
    s = new(2, 1, "BACKGROUND")
    add_title(s, "01 · Background & challenge", "极端高温治理，不只是温度问题", "相同的热环境，也会形成不同的治理优先级。")
    factors = [
        ("H", "Hazard", "热环境强度", CORAL, "heat_hazard"),
        ("E", "Exposure", "谁暴露其中", ORANGE, "population"),
        ("V", "Vulnerability", "谁更加脆弱", GREEN, "vulnerability"),
        ("A", "Adaptive Capacity", "区域能否缓解", WATER, "green_space"),
    ]
    for i, (code, title_, body, color, icon) in enumerate(factors):
        x = .72 + i * 3.10
        add_native_card(s, x, 2.55, 2.70, 1.62, title_, body, color, WHITE, title_size=16.5, body_size=14)
        base.add_picture(s, IDENTITY / f"05_icons/{icon}.png", x + 1.87, 2.76, .52, .52, line=None)
        base.add_text(s, code, x + .22, 3.48, .42, .34, size=20, color=color, bold=True, font=FONT_DATA, margin=0)
    base.add_text(s, "高温风险 = 热环境 × 谁暴露其中 × 谁更脆弱 × 区域能否缓解", .82, 4.70, 11.72, .55, size=21.5, color=NAVY, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, fill=PALE_CORAL, radius=True, margin=.06)
    base.add_text(s, "概念表达，不是新的数学公式", .86, 5.40, 3.5, .22, size=12.5, color=MUTED, margin=0)
    base.add_text(s, "治理者需要回答：哪里最急？为什么？先做什么？依据是什么？", 4.55, 5.40, 7.65, .32, size=17.5, color=CORAL, bold=True, align=PP_ALIGN.RIGHT, margin=0)
    base.set_notes(s, "讲解：城市高温风险不只由温度决定。人口暴露、脆弱人群和绿地适应能力共同改变治理优先级。这里的乘法只是概念表达，不替代后续正式公式。\nEnglish key expression: Heat risk is not a temperature-only problem.")

    # 03 Contents
    s = new(3, None, "CONTENTS")
    add_title(s, "Championship story", "五个章节，一条从数据到行动的决策链")
    chapters = [("01", "背景与问题", "BACKGROUND & CHALLENGE"), ("02", "数据与方法", "DATA & METHODOLOGY"), ("03", "智能诊断", "RISK INTELLIGENCE"), ("04", "行动决策", "ACTION INTELLIGENCE"), ("05", "价值与展望", "IMPACT & OUTLOOK")]
    base.add_line(s, 1.15, 4.05, 12.20, 4.05, LINE, 4)
    for i, (num, zh, en) in enumerate(chapters):
        x = 1.25 + i * 2.70
        base.add_text(s, num, x - .35, 3.66, .70, .70, size=20, color=WHITE if i == 0 else NAVY, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, fill=CORAL if i == 0 else WHITE, line=CORAL, radius=True, margin=0)
        base.add_text(s, zh, x - 1.0, 4.65, 2.0, .33, size=18, color=NAVY, bold=True, align=PP_ALIGN.CENTER, margin=0)
        base.add_text(s, en, x - 1.10, 5.13, 2.20, .36, size=8.5, color=MUTED, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
    base.add_text(s, "DATA  →  DIAGNOSIS  →  EXPLANATION  →  PRIORITY  →  ACTION  →  EVIDENCE", 1.0, 6.10, 11.3, .34, size=15, color=GREEN, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
    base.set_notes(s, "讲解：汇报沿五个章节推进，但核心始终是一条决策链：数据、诊断、解释、优先级、行动和证据。\nEnglish key expression: One decision chain from public data to evidence-bound action.")

    # 04 Public data
    s = new(4, 2, "PUBLIC DATA", context="data")
    add_title(s, "02 · Public data", "真实公开数据构成 HeatSafe 的证据基础", "四类空间数据各自承担明确角色，不由模型自由生成。")
    sources = [
        ("WorldPop 2026", "人口与年龄结构", "Population · 65+ · 0–14", "worldpop", CORAL),
        ("Landsat 9", "地表温度", "Land Surface Temperature", "landsat", ORANGE),
        ("Sentinel-2", "植被与水域", "NDVI · Green · Water", "sentinel_2", GREEN),
        ("ERA5-Land", "时间热强度背景", "Temporal heat context", "era5_land", WATER),
    ]
    for i, (name, role, detail, icon, color) in enumerate(sources):
        x = .72 + i * 3.10
        add_native_card(s, x, 2.55, 2.70, 2.20, name, f"{role}\n{detail}", color, WHITE, title_size=17, body_size=13.5)
        base.add_picture(s, IDENTITY / f"05_icons/{icon}.png", x + 1.86, 3.72, .54, .54, line=None)
    base.add_text(s, "REAL PUBLIC DATA", .78, 5.23, 2.2, .30, size=17, color=GREEN, bold=True, font=FONT_DATA, margin=0)
    base.add_text(s, "Source  →  Variable  →  Spatial processing  →  Evidence", 3.20, 5.23, 6.7, .30, size=16, color=NAVY, bold=True, font=FONT_DATA, margin=0)
    base.add_text(s, "Provenance  ·  Artifact hash  ·  Reproducibility", 3.20, 5.68, 6.3, .23, size=12.5, color=MUTED, font=FONT_DATA, margin=0)
    base.add_text(s, "WHO / UN-Habitat 仅支持治理行动类别，不替代本地风险 Evidence。", 7.10, 6.18, 5.25, .27, size=14, color=CORAL, bold=True, align=PP_ALIGN.RIGHT, margin=0)
    base.set_notes(s, "讲解：WorldPop 提供人口与年龄结构，Landsat 提供地表温度，Sentinel-2 提供植被与水域，ERA5-Land 提供时间热强度背景。每个变量都保留来源和处理记录。\nEnglish key expression: Real public data forms the evidence foundation.")

    # 05 Spatial unit
    s = new(5, 2, "SPATIAL UNIT", context="map")
    add_title(s, "02 · Spatial unit", "从公开数据构建 250 m 城市风险单元", "当前验证范围：杭州 5 km × 5 km 分析区域。")
    add_heat_grid(s, grids, .72, 2.25, .205, selected=True)
    base.add_text(s, "20 × 20  ·  REAL GRID", .76, 6.48, 2.4, .20, size=10.5, color=GREEN, bold=True, font=FONT_DATA, margin=0)
    metrics = [("400", "Total grids", NAVY), ("315", "Analyzable land", GREEN), ("85", "Excluded water", WATER), ("244,916", "Estimated population", CORAL)]
    for i, (value, label, color) in enumerate(metrics):
        x = 5.38 + (i % 2) * 3.10; y = 2.48 + (i // 2) * 1.52
        add_number(s, value, label, x, y, 2.55, color, size=30 if len(value) < 6 else 25)
    base.add_text(s, "5 km × 5 km", 5.40, 5.68, 2.20, .38, size=23, color=NAVY, bold=True, font=FONT_DATA, margin=0)
    base.add_text(s, "Hangzhou Analysis Area", 5.40, 6.12, 2.60, .24, size=12.5, color=MUTED, margin=0)
    base.add_text(s, "250 m", 9.00, 5.68, 1.70, .38, size=23, color=CORAL, bold=True, font=FONT_DATA, margin=0)
    base.add_text(s, "Grid resolution", 9.00, 6.12, 2.0, .24, size=12.5, color=MUTED, margin=0)
    base.add_text(s, "分析区域 ≠ 整个杭州", 9.00, 6.50, 2.6, .23, size=13.5, color=CORAL, bold=True, margin=0)
    base.set_notes(s, "讲解：我们将杭州 5 公里乘 5 公里分析区域统一到 250 米空间单元，共 400 格，其中 315 个可分析陆地，85 个水域格网被排除。\nEnglish key expression: A bounded Hangzhou Analysis Area, not citywide validation.")

    # 06 Transparent risk model
    s = new(6, 2, "RISK MODEL")
    add_title(s, "02 · Transparent model", "风险分数可以被完整拆解", "每一项权重、信号与边界都能被检查。")
    base.add_text(s, "R = 100 × [ 0.40H + 0.25E + 0.20V + 0.15(1-A) ]", .92, 2.40, 11.5, .72, size=27, color=WHITE, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, fill=NAVY, radius=True, margin=0)
    components = [("H", "Hazard", "热危险度", "40%", CORAL), ("E", "Exposure", "人口暴露", "25%", ORANGE), ("V", "Vulnerability", "脆弱性", "20%", GREEN), ("A", "Adaptive Capacity", "适应能力", "15%", WATER)]
    for i, (code, name, zh, weight, color) in enumerate(components):
        x = .92 + i * 3.02
        add_native_card(s, x, 3.55, 2.70, 1.18, name, f"{zh}  ·  weight {weight}", color, WHITE, title_size=15.5, body_size=12.5)
        base.add_text(s, code, x + 2.00, 3.80, .40, .36, size=21, color=color, bold=True, font=FONT_DATA, align=PP_ALIGN.RIGHT, margin=0)
    chips = [("RELATIVE_WITHIN_DEMO_AOI", PALE_BLUE, NAVY), ("PRELIMINARY_HEURISTIC", PALE_CORAL, CORAL), ("WATER EXCLUSION RULE", PALE_BLUE, WATER)]
    for i, (label, fill, color) in enumerate(chips):
        base.add_text(s, label, .96 + i * 4.0, 5.25, 3.50, .34, size=10, color=color, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, fill=fill, radius=True, margin=.02)
    base.add_text(s, "用于当前分析区域内部的相对治理优先级，不代表城市级绝对风险、死亡概率或个体健康概率。", .98, 6.13, 11.40, .42, size=15, color=CORAL, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, fill=PALE_CORAL, radius=True, margin=.05)
    base.set_notes(s, "讲解：风险模型公开展示 H、E、V、A 四项和权重。分数只用于当前分析区域内部的相对治理优先级，不是健康结局概率。\nEnglish key expression: Transparent relative priority, not an absolute health-risk probability.")

    # 07 Where is risk
    s = new(7, 3, "WHERE IS RISK", context="map")
    add_title(s, "03 · Risk intelligence", "315 个陆地格网，风险并非均匀分布")
    add_heat_grid(s, grids, .70, 2.18, .19, selected=True)
    base.add_text(s, "相对热风险 0–100", .72, 6.22, 2.30, .22, size=11.5, color=NAVY, bold=True, margin=0)
    base.add_text(s, "水域单独排除", 3.23, 6.22, 1.30, .22, size=11.5, color=WATER, bold=True, margin=0)
    add_risk_distribution(s, data, 5.05, 2.22, 7.52, 3.30)
    add_number(s, f"{stats['risk_median']:.1f}", "Median", 5.25, 5.72, 1.55, NAVY, size=23)
    add_number(s, f"{stats['risk_p90']:.1f}", "P90", 8.05, 5.72, 1.55, ORANGE, size=23)
    add_number(s, f"{stats['risk_max']:.1f}", "Maximum", 10.75, 5.72, 1.55, CORAL, size=23)
    base.set_notes(s, "讲解：风险空间分布并不均匀。315 个陆地格网的中位数为 53.5，P90 为 77.5，最高值 90.2。颜色只表达当前分析区域内的相对优先级。\nEnglish key expression: The risk distribution is spatially uneven and visibly measurable.")

    # 08 Why top grid
    s = new(8, 3, "WHY THIS GRID")
    add_title(s, "03 · Explainable diagnosis", "为什么这个格网排在第一？", "Top-1 总分、环境上下文与加权贡献可以逐项核查。")
    add_contribution_chart(s, .72, 2.32, 7.0, 3.58)
    base.add_text(s, "TOP-1 GRID", 8.05, 2.32, 1.6, .20, size=9.5, color=GREEN, bold=True, font=FONT_DATA, margin=0)
    base.add_text(s, top["grid_id"], 8.05, 2.68, 4.65, .22, size=10.5, color=NAVY, bold=True, font=FONT_DATA, margin=0)
    add_number(s, f"{top['risk_score']:.1f}", "Risk score", 8.05, 3.20, 1.72, CORAL, size=34)
    add_number(s, "100%", "Percentile", 10.35, 3.20, 1.72, NAVY, size=30)
    evidence = [("1,589", "Population", NAVY), ("51.2°C", "Median LST", ORANGE), ("22.6%", "Green fraction", GREEN)]
    for i, (value, label, color) in enumerate(evidence):
        add_number(s, value, label, 8.05 + (i % 2) * 2.30, 4.50 + (i // 2) * 1.05, 1.85, color, size=21)
    base.add_text(s, "最大加权贡献项为 Hazard 33.6 pts；该结果不表示因果驱动。", .75, 6.34, 11.85, .38, size=16, color=CORAL, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, fill=PALE_CORAL, radius=True, margin=.04)
    base.set_notes(s, "讲解：第一名格网风险为 90.2。Hazard 的加权贡献 33.6 分最高，随后是 Exposure 25.0、Vulnerability 20.0 和 Adaptive deficit 11.6。最大贡献项不是因果驱动。\nEnglish key expression: The largest weighted contribution is not a causal driver.")

    # 09 Simplified grounded Agent
    s = new(9, 3, "GROUNDED AGENT")
    add_title(s, "03 · Grounded AI Agent", "AI 不只展示结果，它能理解、比较并引用 Evidence", "主讲只保留五步产品逻辑，完整工程架构见附录 A3。")
    steps = [("QUESTION", "自然语言意图", CORAL), ("AI PLANNING", "理解与规划", CORAL), ("HEATSAFE TOOLS", "真实查询与比较", WATER), ("EVIDENCE", "事实与字段绑定", GREEN), ("GROUNDED ANSWER", "可追溯回答", GREEN)]
    for i, (name, sub, color) in enumerate(steps):
        x = .60 + i * 2.48
        display_name = {"HEATSAFE TOOLS": "HEATSAFE\nTOOLS", "GROUNDED ANSWER": "GROUNDED\nANSWER"}.get(name, name)
        add_step(s, x, 2.40, 2.12, display_name, sub, str(i + 1), color)
        if i < 4: add_arrow(s, x + 2.14, 2.66, .27)
    base.add_text(s, "“把我现在选中的格网和风险排名第二的格网比较一下，主要差在哪里？”", .72, 3.65, 6.16, .76, size=15.5, color=NAVY, bold=True, fill=WHITE, line=LINE, radius=True, margin=.11)
    base.add_text(s, top["grid_id"], .82, 4.60, 4.30, .20, size=10, color=CORAL, bold=True, font=FONT_DATA, margin=0)
    base.add_text(s, f"Risk {top['risk_score']:.1f}  ·  Population {top['population_total']:,.0f}", .82, 4.93, 3.7, .22, size=12, color=NAVY, font=FONT_DATA, margin=0)
    base.add_text(s, second["grid_id"], .82, 5.39, 4.30, .20, size=10, color=ORANGE, bold=True, font=FONT_DATA, margin=0)
    base.add_text(s, f"Risk {second['risk_score']:.1f}  ·  Population {second['population_total']:,.0f}", .82, 5.72, 3.7, .22, size=12, color=NAVY, font=FONT_DATA, margin=0)
    base.add_text(s, "Evidence IDs [E#]: risk_delta · population_delta · lst_delta · green_delta", .82, 6.20, 5.95, .20, size=9.5, color=GREEN, bold=True, font=FONT_DATA, margin=0)
    base.add_picture(s, WORK_ASSETS / "agent_question_context.png", 7.45, 3.50, 4.95, 2.78, line=LINE)
    base.add_text(s, "LLM handles intent and planning. Facts remain evidence-bound.", 7.45, 6.47, 4.95, .23, size=10.5, color=GREEN, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
    base.set_notes(s, "讲解：用户提出比较问题后，Agent 负责理解意图和规划工具调用；格网、风险值、人口及差异来自 HeatSafe 工具，并绑定 Evidence。\nEnglish key expression: LLM handles intent and planning. Facts remain evidence-bound.")

    # 10 Action Intelligence hero
    s = new(10, 4, "ACTION INTELLIGENCE", dark=True)
    add_title(s, "04 · Grounded action intelligence", "从风险诊断走向可追溯的行动优先级", "这是 HeatSafe 从热风险地图升级为城市治理决策 Agent 的关键一步。", dark=True)
    base.add_text(s, "WHY?", .68, 2.45, 1.6, .24, size=12, color=RGBColor(159,224,183), bold=True, font=FONT_DATA, margin=0)
    contributions = [("Hazard", 33.6, CORAL), ("Exposure", 25.0, ORANGE), ("Vulnerability", 20.0, GREEN), ("Adaptive deficit", 11.6, WATER)]
    for i, (name, value, color) in enumerate(contributions):
        y = 2.86 + i * .70
        base.add_text(s, name, .68, y, 1.45, .21, size=11.5, color=WHITE, bold=True, margin=0)
        bar = slide_bar = s.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, I(2.18), I(y), I(2.40 * value / 36), I(.27))
        bar.fill.solid(); bar.fill.fore_color.rgb = color; bar.line.fill.background()
        base.add_text(s, f"{value:.1f}", 4.67, y, .53, .21, size=11.5, color=color, bold=True, font=FONT_DATA, align=PP_ALIGN.RIGHT, margin=0)
    base.add_text(s, "WHAT FIRST?", 5.48, 2.45, 1.9, .24, size=12, color=RGBColor(159,224,183), bold=True, font=FONT_DATA, margin=0)
    actions = [("01", "热暴露缓解", "Hazard 33.6 pts", CORAL), ("02", "人口暴露管理", "Exposure 25.0 pts", ORANGE), ("03", "脆弱人群保护", "Vulnerability 20.0 pts", GREEN)]
    for i, (rank, name, why, color) in enumerate(actions):
        y = 2.82 + i * 1.05
        add_native_card(s, 5.48, y, 4.02, .84, name, why, color, dark=True, title_size=16, body_size=11.5)
        base.add_text(s, rank, 8.72, y + .23, .46, .26, size=11, color=color, bold=True, font=FONT_DATA, align=PP_ALIGN.RIGHT, margin=0)
    base.add_text(s, "WHY TRUST IT?", 9.88, 2.45, 2.1, .24, size=12, color=RGBColor(159,224,183), bold=True, font=FONT_DATA, margin=0)
    trust = [("Evidence", "local facts", GREEN), ("WHO", "public guidance", GREEN), ("UN-Habitat", "urban guidance", GREEN)]
    for i, (name, sub, color) in enumerate(trust):
        add_native_card(s, 9.88, 2.82 + i * 1.05, 2.75, .84, name, sub, color, dark=True, title_size=15, body_size=11)
    base.add_text(s, "Contribution points determine PRIORITY, not intervention effectiveness.", .72, 6.31, 11.88, .42, size=16, color=CORAL, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, fill=NAVY_2, line=RGBColor(54,80,104), radius=True, margin=.04)
    base.set_notes(s, "讲解：本地 H、E、V、A Evidence 决定什么优先；WHO 和 UN-Habitat 支持可以考虑哪些行动类别。33.6 分解释排序依据，不代表干预后的风险下降。\nEnglish key expression: Contribution points determine priority, not intervention effectiveness.")

    # 11 Trust
    s = new(11, 4, "TRUSTWORTHY AI")
    add_title(s, "04 · Trust boundary", "可信 AI 的关键，也包括知道不能回答什么")
    add_native_card(s, .70, 2.28, 3.38, 2.55, "SUPPORTED", "✓ inspect risk\n✓ compare grids\n✓ explain risk\n✓ query areas\n✓ recommend actions", GREEN, PALE_GREEN, title_size=19, body_size=15)
    add_native_card(s, 4.35, 2.28, 3.42, 2.55, "BOUNDARY", "× intervention-effect number\n× mortality probability\n× citywide absolute risk\n× causal claim", CORAL, PALE_CORAL, title_size=19, body_size=15)
    base.add_text(s, "真实问题", 8.10, 2.30, 1.1, .20, size=9.5, color=MUTED, font=FONT_DATA, margin=0)
    base.add_text(s, "“这些措施能让风险下降多少？”", 8.10, 2.68, 4.45, .52, size=18, color=NAVY, bold=True, fill=WHITE, line=LINE, radius=True, margin=.12)
    base.add_text(s, "SCOPE LIMITATION", 8.10, 3.52, 1.75, .28, size=10.5, color=WHITE, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, fill=CORAL, radius=True, margin=0)
    refusal = "HeatSafe 当前不支持反事实或未来情景数值模拟，也不预测措施实施后的量化效果。可以基于现有 REAL Evidence 提供非量化的行动优先级决策支持。"
    base.add_text(s, refusal, 8.10, 4.03, 4.42, 1.16, size=14.2, color=NAVY, fill=PALE_CORAL, line=None, radius=True, margin=.14)
    for i, (label, color) in enumerate([("EVIDENCE", GREEN), ("VALIDATOR", CORAL), ("GUIDANCE", WATER)]):
        base.add_text(s, label, 8.10 + i * 1.48, 5.55, 1.30, .33, size=9.5, color=color, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, fill=WHITE, line=color, radius=True, margin=0)
    base.add_text(s, "不编造，是可信能力的一部分。", 8.10, 6.22, 4.45, .30, size=16, color=CORAL, bold=True, align=PP_ALIGN.CENTER, margin=0)
    base.set_notes(s, "讲解：HeatSafe 会主动拒绝当前 Evidence 不支持的干预效果数值、死亡概率和因果结论。不编造不是能力不足，而是可信 AI 的能力边界。\nEnglish key expression: HeatSafe knows what the Evidence supports and refuses to invent an effect number.")

    # 12 Impact
    s = new(12, 5, "IMPACT & OUTLOOK", dark=True)
    add_title(s, "05 · Impact & outlook", "从一个分析区域，走向可迁移的城市高温治理架构", dark=True)
    sdgs = [(3, "健康保护"), (10, "空间公平"), (11, "城市韧性"), (13, "气候适应")]
    for i, (code, label) in enumerate(sdgs):
        x = .72 + i * 1.45
        base.add_picture(s, IDENTITY / f"09_sdg/E_SDG_Icons-{code:02d}_official.jpg", x, 2.25, 1.12, 1.12, line=None)
        base.add_text(s, label, x, 3.50, 1.12, .24, size=11.5, color=WHITE, bold=True, align=PP_ALIGN.CENTER, margin=0)
    base.add_text(s, "MIGRATION PATH", 6.72, 2.27, 2.0, .22, size=10, color=RGBColor(159,224,183), bold=True, font=FONT_DATA, margin=0)
    path = [("CHANGE AOI", "分析区域"), ("LOCAL DATA", "本地公开数据"), ("H / E / V / A", "风险诊断"), ("AGENT", "Evidence 约束"), ("GUIDANCE", "地方治理依据"), ("ACTION", "优先行动")]
    for i, (a, b) in enumerate(path):
        x = 6.72 + (i % 3) * 1.95; y = 2.70 + (i // 3) * 1.20
        add_step(s, x, y, 1.66, a, b, str(i + 1), GREEN if i >= 3 else WATER, dark=True)
        if i % 3 < 2: add_arrow(s, x + 1.68, y + .24, .22, CORAL)
    base.add_text(s, "↙", 11.03, 3.57, .45, .30, size=20, color=CORAL, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
    base.add_text(s, "具备迁移路径，不等于已经验证全国或全球城市。", 6.74, 5.15, 5.70, .30, size=14, color=CORAL, bold=True, margin=0)
    base.add_text(s, "HeatSafe 2030", .72, 5.72, 4.0, .45, size=26, color=WHITE, bold=True, margin=0)
    base.add_text(s, "看见热风险，行动有依据。", .74, 6.25, 4.5, .35, size=20, color=CORAL, bold=True, margin=0)
    base.add_text(s, "See the heat risk. Act on evidence.", 6.72, 6.28, 5.70, .26, size=15, color=RGBColor(199,212,224), font=FONT_DATA, align=PP_ALIGN.RIGHT, margin=0)
    base.set_notes(s, "讲解：HeatSafe 对应 SDG 3、10、11 和 13，并提供更换分析区域、本地公开数据和地方 guidance 的迁移路径。我们没有声称已经验证全国或全球城市。\nEnglish key expression: A transferable architecture with explicit validation boundaries.")

    # A1 Data provenance
    s = new(13, None, "A1 · DATA PROVENANCE", appendix=True)
    add_title(s, "Appendix A1", "数据来源、处理口径与可追溯性")
    rows = [
        ("WorldPop 2026", "Population / age structure", "100 m → 250 m fractional-area transfer", "WORLDPOP"),
        ("Landsat 9 C2 L2", "Median LST", "100 m thermal → 250 m aggregation", "LANDSAT_9"),
        ("Sentinel-2 L2A", "NDVI / green / water", "10 m optical → 250 m aggregation", "SENTINEL_2"),
        ("ERA5-Land", "Temporal severity", "Shared AOI temporal context", "ERA5_LAND"),
        ("WHO / UN-Habitat", "Action category guidance", "Public guidance provenance", "GUIDANCE"),
    ]
    for i, (source, role, processing, component) in enumerate(rows):
        y = 2.22 + i * .72
        base.add_text(s, source, .78, y, 2.35, .28, size=15.5, color=NAVY, bold=True, margin=0)
        base.add_text(s, role, 3.25, y, 2.55, .28, size=13.5, color=CORAL, bold=True, margin=0)
        base.add_text(s, processing, 5.98, y, 3.95, .28, size=13, color=MUTED, margin=0)
        base.add_text(s, component, 10.35, y, 1.80, .26, size=9.5, color=GREEN, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, fill=PALE_GREEN, radius=True, margin=0)
        base.add_line(s, .78, y + .47, 12.42, y + .47, LINE, .6)
    base.add_text(s, "Artifact hash  ·  QA contract  ·  Source ID  ·  Evidence ID", .82, 6.20, 7.0, .30, size=15, color=GREEN, bold=True, font=FONT_DATA, margin=0)
    base.set_notes(s, "附录说明：如评委询问可复现性，说明每项数据都保留来源、处理规则、Source ID 和 Evidence 绑定。")

    # A2 Full method
    s = new(14, None, "A2 · FULL METHOD", appendix=True)
    add_title(s, "Appendix A2", "完整风险方法、归一化与水域规则")
    base.add_text(s, "R = 100 × [ 0.40H + 0.25E + 0.20V + 0.15(1-A) ]", .92, 2.18, 11.5, .62, size=25, color=WHITE, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, fill=NAVY, radius=True, margin=0)
    method = [
        ("H", "0.7 × within-AOI spatial LST percentile + 0.3 × ERA5 temporal severity", CORAL),
        ("E", "Normalized log1p population proxy", ORANGE),
        ("V", "0.7 × elderly share (65+) + 0.3 × child share (0–14)", GREEN),
        ("A", "Green fraction among valid land pixels; risk term uses 1-A", WATER),
    ]
    for i, (code, desc, color) in enumerate(method):
        y = 3.20 + i * .62
        base.add_text(s, code, .95, y, .42, .32, size=18, color=color, bold=True, font=FONT_DATA, margin=0)
        base.add_text(s, desc, 1.60, y, 9.90, .32, size=14.5, color=NAVY, margin=0)
    add_native_card(s, .95, 5.90, 5.55, .72, "Scope", "RELATIVE_WITHIN_DEMO_AOI · PRELIMINARY_HEURISTIC", WATER, PALE_BLUE, title_size=14, body_size=11.5)
    add_native_card(s, 6.78, 5.90, 5.55, .72, "Water rule", "water fraction ≥ 0.50 → NON_URBAN_WATER → no risk score", WATER, PALE_BLUE, title_size=14, body_size=11.5)
    base.set_notes(s, "附录说明：公式、权重、归一化和水域排除规则均与冻结科学文件一致。")

    # A3 Agent architecture
    s = new(15, None, "A3 · AGENT ARCHITECTURE", appendix=True)
    add_title(s, "Appendix A3", "完整 Grounded Agent 架构与 8 个公开工具")
    base.add_picture(s, IDENTITY / "07_agent_architecture/grounded_agent_architecture.png", .70, 2.05, 7.50, 4.20, line=LINE)
    tools = ["get_demo_summary", "inspect_grid", "list_hotspots", "compare_grids", "query_grids", "explain_risk", "get_methodology", "recommend_actions"]
    for i, tool in enumerate(tools):
        base.add_text(s, tool, 8.55, 2.15 + i * .49, 3.70, .30, size=9.5, color=NAVY, bold=True, font=FONT_DATA, valign=MSO_ANCHOR.MIDDLE, fill=WHITE, line=LINE, radius=True, margin=.05)
    base.add_text(s, "Evidence Ledger → Renderer → Validator", 8.55, 6.15, 3.65, .30, size=12.5, color=GREEN, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
    base.set_notes(s, "附录说明：完整架构展示 LLM 规划、公开工具、Data Service、Evidence Ledger、确定性渲染和严格验证的顺序。")

    # A4 Product evidence
    s = new(16, None, "A4 · PRODUCT EVIDENCE", appendix=True)
    add_title(s, "Appendix A4", "热点、比较、查询与 Action Cards 的真实产品证据")
    base.add_picture(s, REPORTS / "ppt_assets/selected_grid_detail.png", .68, 2.08, 3.65, 4.50, line=LINE)
    base.add_picture(s, REPORTS / "ppt_assets/agent_compare.png", 4.82, 2.08, 3.65, 4.50, line=LINE)
    base.add_picture(s, REPORTS / "ppt_assets/action_cards.png", 8.96, 2.08, 3.65, 4.50, line=LINE)
    for x, label, color in [(1.50, "SELECTED GRID", NAVY), (5.90, "AGENT", CORAL), (9.75, "ACTION CARDS", GREEN)]:
        base.add_text(s, label, x, 6.65, 1.8, .26, size=9.5, color=color, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
    base.set_notes(s, "附录说明：三张裁剪图保留 Selected Grid、Agent 和 Action Card 的真实界面证据，不使用缩小到不可读的整页截图。")

    # A5 Verification
    s = new(17, None, "A5 · VERIFICATION", appendix=True)
    add_title(s, "Appendix A5", "工程验证、历史边界与科学文件不变性", "这些结果代表工程验证，不代表科学模型准确率。")
    checks = [("Backend", "425/425", GREEN), ("Frontend", "32/32", GREEN), ("Offline Agent", "50/50", GREEN), ("Science hashes", "UNCHANGED", GREEN), ("Secret audit", "PASS", GREEN), ("M5B.6 holdout", "12/18", CORAL)]
    for i, (label, value, color) in enumerate(checks):
        x = .72 + (i % 3) * 4.14; y = 2.40 + (i // 3) * 1.55
        add_native_card(s, x, y, 3.70, 1.12, label, value, color, WHITE, title_size=15, body_size=22)
    base.add_text(s, "M5B.6 unseen holdout = 12/18", .78, 5.82, 4.00, .31, size=16, color=CORAL, bold=True, font=FONT_DATA, margin=0)
    base.add_text(s, "历史未见自然语言规划泛化边界被原样保留，没有为了 PPT 重新跑或追分。", 4.58, 5.82, 7.70, .34, size=14.5, color=NAVY, bold=True, margin=0)
    base.add_text(s, "Engineering verification ≠ scientific model accuracy", .78, 6.40, 6.40, .23, size=12.5, color=MUTED, font=FONT_DATA, margin=0)
    base.set_notes(s, "附录说明：425、32 和 50 分别是工程测试与离线 Agent 评估通过数，不是风险模型准确率。历史 12/18 必须诚实披露。")

    # A6 Limitations
    s = new(18, None, "A6 · LIMITATIONS", appendix=True)
    add_title(s, "Appendix A6", "能力边界与可复现条件", "可信度来自明确知道目前能做什么、不能做什么。")
    limits = [
        "当前结果仅表示杭州 5 km × 5 km 分析区域内部的相对风险。",
        "模型状态为 PRELIMINARY_HEURISTIC，不进行因果政策优化。",
        "不预测干预效果、死亡概率、个体健康概率或城市级绝对风险。",
        "Provider 可用性影响自然语言规划体验，但关键事实仍由工具与 Evidence 约束。",
        "迁移需要新的 AOI、当地公开数据、质量检查和地方治理 guidance。",
        "科学 JSON / GeoJSON、Source ID、QA 合同和哈希支持结果复核。",
    ]
    for i, item in enumerate(limits):
        y = 2.20 + i * .66
        base.add_text(s, f"0{i+1}", .82, y, .55, .28, size=12, color=CORAL if i < 4 else GREEN, bold=True, font=FONT_DATA, margin=0)
        base.add_text(s, item, 1.52, y, 10.65, .31, size=15, color=NAVY, bold=i in (2, 5), margin=0)
        base.add_line(s, 1.52, y + .43, 12.20, y + .43, LINE, .6)
    base.add_text(s, "HeatSafe 2030  ·  看见热风险，行动有依据。", .82, 6.36, 11.35, .36, size=19, color=GREEN, bold=True, align=PP_ALIGN.CENTER, margin=0)
    base.set_notes(s, "附录说明：当前边界不被隐藏。扩展到新城市需要新的 AOI、数据、质量检查和地方治理依据。")

    prs.core_properties.title = "热韧智行 · HeatSafe 2030 Championship Deck V2"
    prs.core_properties.subject = "2026 联合国数据马拉松中国赛 · Grounded urban heat action intelligence"
    prs.core_properties.author = "热韧智行"
    prs.core_properties.comments = "Generated by scripts/build_championship_ppt_v2.py; science and Agent behavior unchanged."
    prs.save(OUT)
    print(json.dumps({"pptx": str(OUT), "slides": len(prs.slides), "notes": sum(bool(s.notes_slide.notes_text_frame.text.strip()) for s in prs.slides), "source_data_sha256": hashlib.sha256(DATA_PATH.read_bytes()).hexdigest()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    build_deck()
