#!/usr/bin/env python3
"""Build the 20-slide HeatSafe 2030 final competition deck.

V3 reorganizes the approved V2 evidence into five formal competition sections.
It reads frozen artifacts and existing visual assets only; it does not mutate
science, Agent, action-intelligence, backend, or frontend files.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.chart.data import ChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

import build_competition_ppt as base
import build_championship_ppt_v2 as v2


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
DATA_PATH = ROOT / "data/processed/analysis/heatsafe_demo_v1_2026.json"
IDENTITY = REPORTS / "ppt_assets/competition_identity_v1"
OFFICIAL = REPORTS / "ppt_assets/official_branding"
SCREENSHOTS = REPORTS / "screenshots"
ASSETS = REPORTS / "ppt_assets/championship_v3"
OUT = REPORTS / "HeatSafe2030_UN_Data_Marathon_CN_CHAMPIONSHIP_FINAL.pptx"

W, H = v2.W, v2.H
NAVY, NAVY_2 = v2.NAVY, v2.NAVY_2
CORAL, ORANGE, GREEN, WATER = v2.CORAL, v2.ORANGE, v2.GREEN, v2.WATER
LIGHT, WHITE, INK, MUTED, LINE = v2.LIGHT, v2.WHITE, v2.INK, v2.MUTED, v2.LINE
PALE_CORAL, PALE_GREEN, PALE_BLUE = v2.PALE_CORAL, v2.PALE_GREEN, v2.PALE_BLUE
FONT, FONT_DATA = v2.FONT, v2.FONT_DATA

base.FONT_BODY = FONT
base.FONT_DATA = FONT_DATA

SECTION_ZH = ["研究背景", "解决方案", "智能体应用", "成果展示", "实践价值"]
SECTION_EN = ["RESEARCH BACKGROUND", "SOLUTION", "AGENT APPLICATION", "RESULTS", "PRACTICAL VALUE"]


def I(value: float):
    return Inches(value)


def add_header(slide, page: int, chapter: int, label: str, *, dark: bool = False):
    color = WHITE if dark else NAVY
    muted = RGBColor(187, 202, 216) if dark else MUTED
    line = RGBColor(52, 75, 98) if dark else LINE
    v2.add_mark_c(slide, dark=dark)
    base.add_text(slide, "热韧智行  ·  HeatSafe 2030", .82, .22, 2.95, .25,
                  size=10.5, color=color, bold=True, margin=0)
    start_x = 5.35
    widths = [1.35, 1.24, 1.50, 1.22, 1.35]
    gap = .12
    x = start_x
    for idx, (zh, width) in enumerate(zip(SECTION_ZH, widths), 1):
        active = idx == chapter
        base.add_text(slide, f"0{idx}  {zh}", x, .22, width, .25,
                      size=9.0, color=CORAL if active else muted, bold=active,
                      align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0)
        if active:
            base.add_line(slide, x + .08, .55, x + width - .08, .55, CORAL, 2.2)
        x += width + gap
    base.add_line(slide, .35, .68, 12.98, .68, line, .7)
    base.add_line(slide, .35, 7.15, 12.98, 7.15, line, .7)
    base.add_text(slide, "2026 联合国数据马拉松中国赛", .36, 7.22, 2.85, .15,
                  size=7.5, color=muted, margin=0)
    base.add_text(slide, f"{page:02d}  ·  {label}", 10.30, 7.22, 2.65, .15,
                  size=7.5, color=muted, font=FONT_DATA, align=PP_ALIGN.RIGHT, margin=0)


def add_title(slide, section: int, title: str, subtitle: str | None = None,
              *, dark: bool = False, section_open: bool = False):
    color = WHITE if dark else NAVY
    muted = RGBColor(191, 207, 220) if dark else MUTED
    if section_open:
        base.add_text(slide, f"0{section}", 10.65, .86, 1.95, .82, size=49,
                      color=RGBColor(56, 79, 101) if dark else RGBColor(229, 235, 241),
                      bold=True, font=FONT_DATA, align=PP_ALIGN.RIGHT, margin=0)
    base.add_text(slide, f"0{section} · {SECTION_EN[section - 1]}", .62, .91, 6.2, .20,
                  size=9.5, color=GREEN if dark else CORAL, bold=True,
                  font=FONT_DATA, margin=0)
    base.add_text(slide, title, .62, 1.20, 11.90, .56, size=29,
                  color=color, bold=True, margin=0)
    if subtitle:
        base.add_text(slide, subtitle, .64, 1.83, 11.70, .34, size=14.5,
                      color=muted, margin=0)


def add_section_tag(slide, text: str, x: float, y: float, w: float, color=CORAL):
    return base.add_text(slide, text, x, y, w, .31, size=10.5, color=color,
                         bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER,
                         valign=MSO_ANCHOR.MIDDLE, fill=WHITE, line=color,
                         radius=True, margin=.02)


def add_top10_heat_grid(slide, grids, top10, x, y, cell=.19):
    ranks = {item["grid_id"]: i for i, item in enumerate(top10, 1)}
    for grid in grids:
        gx = x + int(grid["column"]) * cell
        gy = y + int(grid["row"]) * cell
        shape = slide.shapes.add_shape(
            MSO_AUTO_SHAPE_TYPE.RECTANGLE, I(gx), I(gy), I(cell - .004), I(cell - .004)
        )
        shape.fill.solid()
        shape.fill.fore_color.rgb = WATER if grid["analysis_status"] == "NON_URBAN_WATER" else v2.rgb_hex(float(grid["risk_score"]))
        if grid["grid_id"] in ranks:
            shape.line.color.rgb = NAVY if ranks[grid["grid_id"]] > 1 else CORAL
            shape.line.width = Pt(1.8 if ranks[grid["grid_id"]] > 1 else 2.8)
        else:
            shape.line.color.rgb = WHITE
            shape.line.width = Pt(.25)


def add_top10_chart(slide, top_rows, x, y, w, h):
    chart_data = ChartData()
    labels = [f"{i:02d}  R{g['row']}-C{g['column']}  ·  Pop {g['population_total']:,.0f}" for i, g in enumerate(top_rows, 1)]
    chart_data.categories = labels
    chart_data.add_series("Risk score", [round(g["risk_score"], 1) for g in top_rows])
    chart = slide.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, I(x), I(y), I(w), I(h), chart_data).chart
    chart.has_legend = False
    chart.has_title = False
    chart.value_axis.minimum_scale = 80
    chart.value_axis.maximum_scale = 92
    chart.value_axis.major_unit = 2
    chart.value_axis.has_major_gridlines = True
    chart.value_axis.major_gridlines.format.line.color.rgb = LINE
    chart.value_axis.major_gridlines.format.line.width = Pt(.7)
    chart.value_axis.tick_labels.font.name = FONT_DATA
    chart.value_axis.tick_labels.font.size = Pt(9)
    chart.value_axis.tick_labels.font.color.rgb = MUTED
    chart.category_axis.reverse_order = True
    chart.category_axis.tick_labels.font.name = FONT_DATA
    chart.category_axis.tick_labels.font.size = Pt(9.5)
    chart.category_axis.tick_labels.font.color.rgb = NAVY
    series = chart.plots[0].series[0]
    for i, point in enumerate(series.points):
        point.format.fill.solid()
        point.format.fill.fore_color.rgb = CORAL if i == 0 else ORANGE
        point.format.line.color.rgb = WHITE
    chart.plots[0].has_data_labels = True
    labels_obj = chart.plots[0].data_labels
    labels_obj.position = XL_LABEL_POSITION.OUTSIDE_END
    labels_obj.number_format = "0.0"
    labels_obj.font.name = FONT_DATA
    labels_obj.font.size = Pt(10)
    labels_obj.font.bold = True
    labels_obj.font.color.rgb = NAVY
    return chart


def prepare_assets():
    ASSETS.mkdir(parents=True, exist_ok=True)
    v2.prepare_product_assets()

    crops = [
        (SCREENSHOTS / "m5d2_zh_1920_overview.png", "platform_overview.png", (150, 65, 1760, 1070)),
        (SCREENSHOTS / "m5d2_zh_1920_overview.png", "platform_map.png", (170, 420, 1320, 1070)),
        (SCREENSHOTS / "m5d2_zh_1920_overview.png", "selected_grid.png", (1050, 475, 1750, 680)),
        (SCREENSHOTS / "m5d2_zh_1440_agent_actions.png", "agent_panel.png", (1000, 345, 1395, 485)),
        (SCREENSHOTS / "m5d2_zh_1440_priority_actions.png", "action_panel.png", (1010, 75, 1390, 225)),
    ]
    for source, name, box in crops:
        with Image.open(source).convert("RGB") as im:
            im.crop(box).save(ASSETS / name, quality=96)


def build_deck():
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    grids = data["grids"]
    stats = data["summary"]
    by_id = {g["grid_id"]: g for g in grids}
    top_rows = [by_id[item["grid_id"]] for item in stats["top_10_hotspots"]]
    top, second = top_rows[0], top_rows[1]
    prepare_assets()

    prs = Presentation()
    prs.slide_width = I(W)
    prs.slide_height = I(H)
    blank = prs.slide_layouts[6]

    def new(page: int, chapter: int, label: str, *, dark=False, context=None):
        slide = prs.slides.add_slide(blank)
        v2.add_bg(slide, dark=dark, context=context)
        add_header(slide, page, chapter, label, dark=dark)
        return slide

    # 01 Cover
    s = prs.slides.add_slide(blank)
    v2.add_bg(s, dark=True)
    v2.add_logo_row(s)
    v2.add_mark_b(s, .58, 1.12, 1.25, dark=True)
    base.add_text(s, "热韧智行", 1.18, 1.22, 2.20, .31, size=16,
                  color=RGBColor(159, 224, 183), bold=True, margin=0)
    base.add_text(s, "HeatSafe 2030", .58, 1.92, 6.15, .72, size=41,
                  color=WHITE, bold=True, margin=0)
    base.add_text(s, "看见热风险，行动有依据。", .60, 2.78, 5.95, .52,
                  size=27, color=CORAL, bold=True, margin=0)
    base.add_text(s, "See the heat risk. Act on evidence.", .62, 3.42, 5.60, .30,
                  size=16, color=RGBColor(199, 212, 224), margin=0)
    base.add_text(s, "城市高温风险诊断与有依据的\n智能行动决策平台", .62, 4.20, 5.65, .88,
                  size=20, color=WHITE, bold=True, margin=0)
    v2.add_heat_grid(s, grids, 8.25, 1.23, .205, selected=True)
    base.add_text(s, "REAL PUBLIC DATA", 8.27, 5.58, 1.85, .20, size=9.5,
                  color=GREEN, bold=True, font=FONT_DATA, margin=0)
    base.add_text(s, "20 × 20 GRID  ·  250 m  ·  RELATIVE RISK", 8.27, 5.90, 4.10, .22,
                  size=10, color=RGBColor(199, 212, 224), font=FONT_DATA, margin=0)
    base.add_text(s, "2026 联合国数据马拉松中国赛", .62, 6.68, 4.2, .24,
                  size=13.5, color=RGBColor(199, 212, 224), margin=0)
    base.set_notes(s, "开场先讲项目主张：热韧智行的 HeatSafe 2030 使用真实公开数据识别城市热风险，并让智能体把风险解释转化为有证据边界的行动优先级。")

    # 02 Contents
    s = prs.slides.add_slide(blank)
    v2.add_bg(s)
    v2.add_mark_c(s)
    base.add_text(s, "热韧智行  ·  HeatSafe 2030", .82, .22, 3.0, .25,
                  size=10.5, color=NAVY, bold=True, margin=0)
    base.add_line(s, .35, .68, 12.98, .68, LINE, .7)
    base.add_text(s, "CONTENTS", .62, 1.00, 2.2, .20, size=10, color=CORAL,
                  bold=True, font=FONT_DATA, margin=0)
    base.add_text(s, "目录", .62, 1.36, 5.8, .56, size=31,
                  color=NAVY, bold=True, margin=0)
    base.add_text(s, "从城市热风险识别，到有依据的治理行动", .64, 1.96, 6.55, .24,
                  size=13.5, color=MUTED, margin=0)
    toc = [
        ("01", "研究背景", "RESEARCH BACKGROUND", CORAL),
        ("02", "解决方案", "SOLUTION", ORANGE),
        ("03", "智能体应用", "AGENT APPLICATION", GREEN),
        ("04", "成果展示", "RESULTS", CORAL),
        ("05", "实践价值", "PRACTICAL VALUE", WATER),
    ]
    for i, (num, zh, en, color) in enumerate(toc):
        x = .58 + i * 2.53
        base.add_text(s, "", x, 2.48, 2.25, 2.76, fill=WHITE, line=LINE,
                      radius=True, margin=0)
        base.add_text(s, num, x + .16, 2.68, .70, .42, size=23, color=color,
                      bold=True, font=FONT_DATA, margin=0)
        base.add_text(s, zh, x + .16, 3.45, 1.88, .40, size=19, color=NAVY,
                      bold=True, margin=0)
        base.add_text(s, en, x + .16, 4.02, 1.88, .45, size=9.5, color=MUTED,
                      bold=True, font=FONT_DATA, margin=0)
        base.add_text(s, "", x + .16, 4.83, 1.32, .07, fill=color, margin=0)
    base.add_text(s, "DATA  →  DIAGNOSIS  →  EXPLANATION  →  PRIORITY  →  ACTION  →  EVIDENCE",
                  .82, 6.18, 11.70, .34, size=15, color=GREEN, bold=True,
                  font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
    base.set_notes(s, "这里是五章目录：从城市热风险识别开始，经过解决方案和智能体应用，落到成果展示与实践价值。贯穿始终的是从数据到行动再到证据的决策链。")

    # 03 Research background: four-factor urban risk
    s = new(3, 1, "RESEARCH BACKGROUND", context="map")
    add_title(s, 1, "极端高温，正在从气象问题变成城市治理问题",
              "相同热环境下，人口、脆弱性与适应能力会改变治理优先级。", section_open=True)
    center = s.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.OVAL, I(5.18), I(2.55), I(2.95), I(2.10))
    center.fill.solid(); center.fill.fore_color.rgb = NAVY
    center.line.color.rgb = CORAL; center.line.width = Pt(2)
    base.add_text(s, "城市热风险", 5.48, 3.00, 2.35, .40, size=22,
                  color=WHITE, bold=True, align=PP_ALIGN.CENTER, margin=0)
    base.add_text(s, "URBAN HEAT RISK", 5.48, 3.55, 2.35, .24, size=10,
                  color=RGBColor(159, 224, 183), bold=True, font=FONT_DATA,
                  align=PP_ALIGN.CENTER, margin=0)
    factors = [
        ("H", "Hazard", "热环境强度", .72, 2.35, CORAL, "heat_hazard"),
        ("E", "Exposure", "人口暴露", 9.55, 2.35, ORANGE, "population"),
        ("V", "Vulnerability", "老年人 / 儿童", .72, 4.65, GREEN, "vulnerability"),
        ("A", "Adaptive Capacity", "绿地与缓解能力", 9.55, 4.65, WATER, "green_space"),
    ]
    for code, name, body, x, y, color, icon in factors:
        v2.add_native_card(s, x, y, 2.82, 1.35, name, body, color, WHITE,
                           title_size=16, body_size=13.5)
        base.add_text(s, code, x + 2.06, y + .20, .42, .35, size=21,
                      color=color, bold=True, font=FONT_DATA, align=PP_ALIGN.RIGHT, margin=0)
        base.add_picture(s, IDENTITY / f"05_icons/{icon}.png", x + 2.04, y + .71, .48, .48, line=None)
    for x1, y1, x2, y2, color in [
        (3.55, 3.03, 5.17, 3.35, CORAL), (9.55, 3.03, 8.13, 3.35, ORANGE),
        (3.55, 5.30, 5.36, 4.34, GREEN), (9.55, 5.30, 7.95, 4.34, WATER),
    ]:
        base.add_line(s, x1, y1, x2, y2, color, 1.8)
    base.add_text(s, "治理者需要回答：哪里最急？为什么？先做什么？依据是什么？",
                  2.15, 6.23, 9.05, .38, size=18, color=CORAL, bold=True,
                  align=PP_ALIGN.CENTER, margin=0)
    base.set_notes(s, "高温治理不能只看温度。同样的热环境落在不同人口、脆弱人群和绿地条件上，会形成不同的优先级，因此它已经是一个空间治理问题。")

    # 04 Research background: gap
    s = new(4, 1, "RESEARCH BACKGROUND")
    add_title(s, 1, "从“哪里热”到“先做什么”",
              "传统热风险地图给出空间起点，治理还需要优先级、解释和行动。")
    questions = [
        ("01", "哪里应该优先治理？", "PRIORITY"),
        ("02", "为什么这个区域优先？", "EXPLANATION"),
        ("03", "现在应该先做什么？", "ACTION"),
    ]
    for i, (num, question, tag) in enumerate(questions):
        y = 2.28 + i * 1.18
        base.add_text(s, num, .78, y, .55, .48, size=14, color=WHITE, bold=True,
                      font=FONT_DATA, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
                      fill=CORAL, radius=True, margin=0)
        base.add_text(s, question, 1.55, y, 4.45, .48, size=20, color=NAVY,
                      bold=True, valign=MSO_ANCHOR.MIDDLE, margin=0)
        add_section_tag(s, tag, 4.68, y + .08, 1.28, GREEN)
    base.add_text(s, "HEAT MAP", 6.62, 2.47, 1.75, .30, size=15, color=WATER,
                  bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
    base.add_text(s, "WHERE", 6.62, 3.00, 1.75, .28, size=14, color=MUTED,
                  font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
    base.add_arrow(s, 8.42, 3.12, .86, CORAL)
    base.add_text(s, "HEATSAFE 2030", 9.45, 2.28, 2.72, .38, size=22, color=NAVY,
                  bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
    base.add_text(s, "DECISION INTELLIGENCE", 9.08, 2.78, 3.42, .25, size=11,
                  color=CORAL, bold=True, font=FONT_DATA,
                  align=PP_ALIGN.CENTER, margin=0)
    base.add_text(s, "从空间显示，走向可追溯的城市高温决策智能", 8.62, 3.40, 4.28, .70,
                  size=18, color=WHITE, bold=True, align=PP_ALIGN.CENTER,
                  valign=MSO_ANCHOR.MIDDLE, fill=NAVY, line=CORAL, radius=True, margin=.08)
    for i, label in enumerate(["PRIORITY", "EXPLANATION", "ACTION"]):
        x = 8.68 + i * 1.40
        base.add_text(s, label, x, 4.42, 1.28, .30, size=10.5, color=GREEN,
                      bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER,
                      fill=PALE_GREEN, radius=True, margin=.02)
    base.add_text(s, "FROM", 6.86, 4.42, 1.18, .22, size=9.5, color=WATER,
                  bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
    base.set_notes(s, "地图只是起点。治理者还需要知道哪里优先、为什么优先以及现在先做什么。HeatSafe 把这三个问题收束成 Priority、Explanation 和 Action，并为每一步保留 Evidence。")

    # 05 Solution overview
    s = new(5, 2, "SOLUTION")
    add_title(s, 2, "HeatSafe 2030：从公开数据到行动决策的完整闭环",
              "每一步都保留可检查的数据来源、方法和 Evidence。", section_open=True)
    stages = [
        ("PUBLIC DATA", "公开数据", "01", CORAL),
        ("250 m GRID", "空间对齐", "02", WATER),
        ("H / E / V / A", "风险信号", "03", ORANGE),
        ("RELATIVE RISK", "优先排序", "04", CORAL),
        ("GROUNDED AGENT", "理解与规划", "05", GREEN),
        ("ACTION PRIORITY", "行动顺序", "06", GREEN),
        ("EVIDENCE", "依据与边界", "07", GREEN),
    ]
    for i, (name, sub, num, color) in enumerate(stages):
        x = .48 + i * 1.82
        v2.add_step(s, x, 2.68, 1.55, name.replace(" ", "\n", 1) if len(name) > 12 else name,
                    sub, num, color)
        if i < len(stages) - 1:
            v2.add_arrow(s, x + 1.56, 2.98, .24, CORAL)
    base.add_text(s, "DATA", .72, 4.45, 1.35, .28, size=13, color=CORAL,
                  bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
    base.add_line(s, 2.00, 4.58, 4.08, 4.58, LINE, 2)
    base.add_text(s, "DIAGNOSIS + EXPLANATION", 4.15, 4.45, 3.20, .28, size=13,
                  color=ORANGE, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
    base.add_line(s, 7.35, 4.58, 8.42, 4.58, LINE, 2)
    base.add_text(s, "ACTION + EVIDENCE", 8.50, 4.45, 3.55, .28, size=13,
                  color=GREEN, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
    base.add_text(s, "真实数据告诉我们哪里优先，可信 AI 解释为什么优先，并把 Evidence 转化为有依据的行动。",
                  1.05, 5.50, 11.25, .78, size=18, color=NAVY, bold=True,
                  align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
                  fill=PALE_GREEN, radius=True, margin=.08)
    base.set_notes(s, "这是项目总览：四类公开数据先统一到 250 米格网，再形成可解释的 H、E、V、A 风险，随后由 Grounded Agent 调用工具、引用 Evidence 并生成行动优先级。")

    # 06 Public data and provenance
    s = new(6, 2, "SOLUTION", context="data")
    add_title(s, 2, "公开数据构成可追溯的城市热风险基础",
              "风险分析数据与治理 guidance 分工明确，不能混为一类。")
    sources = [
        ("WorldPop 2026", "人口 / 年龄结构", "100 m → 250 m", CORAL, "worldpop"),
        ("Landsat 9", "地表温度 LST", "100 m → 250 m", ORANGE, "landsat"),
        ("Sentinel-2", "NDVI / 绿地 / 水域", "10 m → 250 m", GREEN, "sentinel_2"),
        ("ERA5-Land", "时间热强度背景", "AOI temporal context", WATER, "era5_land"),
    ]
    for i, (name, role, align, color, icon) in enumerate(sources):
        x = .62 + i * 3.10
        v2.add_native_card(s, x, 2.38, 2.74, 1.78, name, f"{role}\n{align}", color,
                           WHITE, title_size=16.5, body_size=13)
        base.add_picture(s, IDENTITY / f"05_icons/{icon}.png", x + 1.96, 3.35, .45, .45, line=None)
    base.add_text(s, "RISK ANALYSIS DATA", .76, 4.52, 2.25, .26, size=11,
                  color=CORAL, bold=True, font=FONT_DATA, margin=0)
    base.add_text(s, "Source  →  Variable  →  250 m aligned HeatSafe grid  →  Source ID / Evidence ID",
                  2.78, 4.50, 9.52, .32, size=14.5, color=NAVY, bold=True,
                  font=FONT_DATA, margin=0)
    base.add_text(
        s,
        "WorldPop — Univ. of Southampton / public Data Portal  ·  Landsat 9 — NASA / USGS / public STAC\n"
        "Sentinel-2 — EU / ESA Copernicus / public STAC  ·  ERA5-Land — C3S / ECMWF / public CDS API",
        .78, 4.82, 11.75, .36, size=8.8, color=MUTED, font=FONT_DATA,
        align=PP_ALIGN.CENTER, margin=0,
    )
    v2.add_native_card(s, .72, 5.25, 5.56, 1.05, "WHO / UN-Habitat",
                       "公开治理 guidance：支持可以考虑哪些行动类别", GREEN, PALE_GREEN,
                       title_size=16, body_size=13)
    v2.add_native_card(s, 6.72, 5.25, 5.56, 1.05, "本地 HeatSafe Evidence",
                       "风险事实：决定哪里优先、为什么优先", CORAL, PALE_CORAL,
                       title_size=16, body_size=13)
    base.add_text(s, "WHO / UN-Habitat — 官方公共 guidance 门户  ·  Guidance 不替代本地风险 Evidence。",
                  2.40, 6.48, 8.55, .27, size=11.5, color=CORAL, bold=True,
                  align=PP_ALIGN.CENTER, margin=0)
    base.set_notes(s, "WorldPop、Landsat、Sentinel 和 ERA5-Land承担风险分析；WHO 与 UN-Habitat 只支撑行动类别。页面同时列明来源机构和公开获取入口，所有空间数据统一到 250 米网格，并保留来源、哈希和 Evidence ID。")

    # 07 Spatial unit
    s = new(7, 2, "SOLUTION", context="map")
    add_title(s, 2, "统一到 250 m 空间单元，让多源数据可以被比较",
              "当前验证范围：杭州 5 km × 5 km 分析区域。")
    v2.add_heat_grid(s, grids, .68, 2.20, .205, selected=True)
    base.add_text(s, "20 × 20  ·  REAL GRID", .73, 6.46, 2.50, .20, size=10.5,
                  color=GREEN, bold=True, font=FONT_DATA, margin=0)
    metrics = [
        ("400", "Total grids", NAVY), ("315", "Analyzable land", GREEN),
        ("85", "Excluded water", WATER), ("244,916", "Estimated population", CORAL),
        ("5 km × 5 km", "Hangzhou Analysis Area", NAVY), ("250 m", "Grid resolution", CORAL),
    ]
    for i, (value, label, color) in enumerate(metrics):
        x = 5.25 + (i % 2) * 3.55
        y = 2.28 + (i // 2) * 1.36
        v2.add_number(s, value, label, x, y, 3.0, color,
                      size=30 if len(value) < 7 else 23)
    base.add_text(s, "water fraction ≥ 0.50  →  NON_URBAN_WATER  →  no risk score",
                  5.28, 6.20, 6.96, .37, size=13.5, color=WATER, bold=True,
                  font=FONT_DATA, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
                  fill=PALE_BLUE, radius=True, margin=.04)
    base.set_notes(s, "多源数据只有对齐到同一空间单元才可比较。当前区域生成 400 个格网，其中 315 个陆地进入排序，85 个水域按冻结规则排除，覆盖估算人口 244,916。")

    # 08 H/E/V/A method
    s = new(8, 2, "SOLUTION")
    add_title(s, 2, "透明 H/E/V/A 模型，将风险拆成可解释的治理信号",
              "公式、归一化、风险范围与水域规则均可检查。")
    base.add_text(s, "Rᵢ = 100 × [ 0.40H + 0.25E + 0.20V + 0.15(1-A) ]",
                  .85, 2.18, 11.65, .68, size=26, color=WHITE, bold=True,
                  font=FONT_DATA, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
                  fill=NAVY, radius=True, margin=0)
    method = [
        ("H", "Hazard", "0.7 × AOI 内 LST 分位 + 0.3 × ERA5 时间严重度", CORAL),
        ("E", "Exposure", "log1p 人口代理变量归一化", ORANGE),
        ("V", "Vulnerability", "0.7 × 65+ 占比 + 0.3 × 0–14 占比", GREEN),
        ("A", "Adaptive Capacity", "有效陆地绿地比例；风险项使用 1-A", WATER),
    ]
    for i, (code, name, desc, color) in enumerate(method):
        x = .78 + (i % 2) * 6.15
        y = 3.20 + (i // 2) * 1.07
        v2.add_native_card(s, x, y, 5.72, .84, f"{code}  {name}", desc,
                           color, WHITE, title_size=15, body_size=12)
    public_labels = [
        ("当前杭州分析区域内相对风险", PALE_BLUE, NAVY),
        ("模型状态：初步启发式", PALE_CORAL, CORAL),
        ("水域单独排除", PALE_BLUE, WATER),
    ]
    for i, (label, fill, color) in enumerate(public_labels):
        base.add_text(s, label, .80 + i * 4.18, 5.52, 3.82, .36, size=13.5,
                      color=color, bold=True, align=PP_ALIGN.CENTER,
                      valign=MSO_ANCHOR.MIDDLE, fill=fill, radius=True, margin=.03)
    base.add_text(s, "Technical contract: RELATIVE_WITHIN_DEMO_AOI · PRELIMINARY_HEURISTIC",
                  .82, 6.08, 6.95, .20, size=8.5, color=MUTED, font=FONT_DATA, margin=0)
    base.add_text(s, "不表示城市级绝对风险、死亡概率、个体健康概率或因果效应。",
                  6.50, 6.40, 5.77, .27, size=13.5, color=CORAL, bold=True,
                  align=PP_ALIGN.RIGHT, margin=0)
    base.set_notes(s, "风险公式完整公开：H、E、V、A 的权重和计算口径均固定。分数只表示当前杭州分析区域内部的相对治理优先级，不是健康结局或因果效应。")

    # 09 Grounded Agent architecture
    s = new(9, 3, "AGENT APPLICATION", context="data")
    add_title(s, 3, "从风险模型升级为有依据的 AI 决策智能体",
              "LLM 负责理解与规划；事实、数值、优先级和边界由工具与 Evidence 控制。",
              section_open=True)
    stages = [
        ("USER", "问题", CORAL), ("GLM AGENT", "intent + planning", CORAL),
        ("PUBLIC TOOLS", "8 tools", WATER), ("DATA SERVICE", "frozen facts", WATER),
        ("EVIDENCE LEDGER", "field binding", GREEN),
        ("RENDERER", "deterministic", GREEN), ("VALIDATOR", "strict guard", GREEN),
        ("GROUNDED ANSWER", "traceable", GREEN),
    ]
    for i, (name, sub, color) in enumerate(stages):
        row, col = divmod(i, 4)
        display_col = col if row == 0 else 3 - col
        x = .62 + display_col * 1.95
        y = 2.42 + row * 1.22
        v2.add_step(s, x, y, 1.65, name.replace(" ", "\n", 1), sub, f"{i+1}", color)
        if row == 0 and col < 3:
            v2.add_arrow(s, x + 1.66, y + .25, .24, CORAL)
        elif row == 1 and col < 3:
            base.add_text(s, "←", x - .29, y + .25, .25, .30, size=20,
                          color=CORAL, bold=True, font=FONT_DATA,
                          align=PP_ALIGN.CENTER, margin=0)
    base.add_text(s, "↓", 6.80, 3.38, .42, .36, size=22, color=CORAL,
                  bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
    base.add_text(s, "CAPABILITY LAYER", 8.72, 2.40, 2.75, .27, size=11,
                  color=CORAL, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
    tool_groups = [
        ("INSPECT", "get_demo_summary · inspect_grid"),
        ("COMPARE", "list_hotspots · compare_grids"),
        ("QUERY", "query_grids · explain_risk"),
        ("RECOMMEND", "get_methodology · recommend_actions"),
    ]
    for i, (capability, tool_names) in enumerate(tool_groups):
        x = 8.15 + (i % 2) * 2.36
        y = 2.88 + (i // 2) * 1.08
        base.add_text(s, "", x, y, 2.12, .77, fill=WHITE, line=LINE,
                      radius=True, margin=.04)
        base.add_text(s, capability, x + .08, y + .13, 1.96, .22, size=13,
                      color=NAVY, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
        base.add_text(s, tool_names, x + .08, y + .46, 1.96, .18, size=7.2,
                      color=MUTED, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
    base.add_text(s, "SUPPORTED", 8.10, 5.10, 1.55, .25, size=10, color=GREEN,
                  bold=True, font=FONT_DATA, margin=0)
    base.add_text(s, "inspect · compare · query · recommend",
                  8.10, 5.48, 4.15, .46, size=11.5, color=NAVY, bold=True, margin=0)
    base.add_text(s, "BOUNDARY", 8.10, 6.05, 1.55, .25, size=10, color=CORAL,
                  bold=True, font=FONT_DATA, margin=0)
    base.add_text(s, "no effect number · mortality probability · causal claim",
                  8.10, 6.38, 4.20, .24, size=10.5, color=CORAL, bold=True,
                  font=FONT_DATA, margin=0)
    base.set_notes(s, "这不是自由生成的聊天机器人。用户问题经过 GLM 规划后调用受控工具能力，事实进入 Evidence Ledger，再由确定性 Renderer 和 Validator 输出有依据的回答。页面上用四类能力呈现八个公开工具，避免把 API 清单误认为产品价值。")

    # 10 Natural-language comparison
    s = new(10, 3, "AGENT APPLICATION")
    add_title(s, 3, "自然语言问题，被转化为真实数据上的可验证比较",
              "案例：比较当前 Top-1 格网与风险排名第二的格网。")
    base.add_text(s, "“把我现在选中的格网和风险排名第二的格网比较一下，主要差在哪里？”",
                  .72, 2.22, 6.45, .66, size=17, color=NAVY, bold=True,
                  fill=WHITE, line=LINE, radius=True, margin=.11)
    colors = [CORAL, ORANGE]
    for i, (g, rank) in enumerate([(top, "TOP 1"), (second, "RANK 2")]):
        y = 3.18 + i * 1.22
        v2.add_native_card(s, .72, y, 6.45, .98, rank,
                           f"{g['grid_id']}\nRisk {g['risk_score']:.1f}  ·  Population {g['population_total']:,.0f}",
                           colors[i], WHITE, title_size=14, body_size=11.5)
    deltas = [
        ("Δ Risk", top["risk_score"] - second["risk_score"], "pts"),
        ("Δ Population", top["population_total"] - second["population_total"], "people"),
        ("Δ LST", top["lst_median_c"] - second["lst_median_c"], "°C"),
        ("Δ Green", 100 * (top["green_fraction_land"] - second["green_fraction_land"]), "pp"),
    ]
    for i, (label, value, unit) in enumerate(deltas):
        x = .75 + i * 1.60
        text = f"{value:+.1f}" if label != "Δ Population" else f"{value:+.0f}"
        base.add_text(s, label, x, 5.80, 1.35, .20, size=9.5, color=MUTED,
                      font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
        base.add_text(s, f"{text} {unit}", x, 6.12, 1.35, .30, size=15,
                      color=CORAL if value > 0 else GREEN, bold=True, font=FONT_DATA,
                      align=PP_ALIGN.CENTER, margin=0)
    base.add_picture(s, v2.WORK_ASSETS / "agent_question_context.png", 7.52, 2.22, 4.78, 3.98, line=LINE)
    base.add_text(s, "Evidence IDs [E#]  ·  request-local field binding",
                  7.52, 6.35, 4.78, .24, size=10.5, color=GREEN, bold=True,
                  font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
    base.set_notes(s, "用户只需要提出比较问题。Agent 识别当前格网和第二名，调用比较工具，并返回风险、人口、地表温度和绿地差异；每个字段通过本次请求内的 Evidence ID 绑定。")

    # 11 Action Intelligence hero
    s = new(11, 3, "AGENT APPLICATION", dark=True)
    add_title(s, 3, "智能体不止解释风险，还给出可追溯的行动优先级",
              "本地 Evidence 决定什么优先；公共 guidance 支持可考虑的行动类别。", dark=True)
    base.add_text(s, "WHY?", .68, 2.42, 1.6, .24, size=12,
                  color=RGBColor(159, 224, 183), bold=True, font=FONT_DATA, margin=0)
    contributions = [("Hazard", 33.6, CORAL), ("Exposure", 25.0, ORANGE),
                     ("Vulnerability", 20.0, GREEN), ("Adaptive deficit", 11.6, WATER)]
    for i, (name, value, color) in enumerate(contributions):
        y = 2.85 + i * .70
        base.add_text(s, name, .68, y, 1.48, .21, size=11.5, color=WHITE,
                      bold=True, margin=0)
        bar = s.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, I(2.18), I(y), I(2.40 * value / 36), I(.27))
        bar.fill.solid(); bar.fill.fore_color.rgb = color; bar.line.fill.background()
        base.add_text(s, f"{value:.1f}", 4.67, y, .53, .21, size=11.5,
                      color=color, bold=True, font=FONT_DATA, align=PP_ALIGN.RIGHT, margin=0)
    base.add_text(s, "WHAT FIRST?", 5.48, 2.42, 1.9, .24, size=12,
                  color=RGBColor(159, 224, 183), bold=True, font=FONT_DATA, margin=0)
    actions = [("01", "热暴露缓解", "Hazard 33.6 pts", CORAL),
               ("02", "人口暴露管理", "Exposure 25.0 pts", ORANGE),
               ("03", "脆弱人群保护", "Vulnerability 20.0 pts", GREEN)]
    for i, (rank, name, why, color) in enumerate(actions):
        y = 2.80 + i * 1.05
        v2.add_native_card(s, 5.48, y, 4.02, .84, name, why, color,
                           dark=True, title_size=16, body_size=11.5)
        base.add_text(s, rank, 8.72, y + .23, .46, .26, size=11, color=color,
                      bold=True, font=FONT_DATA, align=PP_ALIGN.RIGHT, margin=0)
    base.add_text(s, "WHY TRUST IT?", 9.88, 2.42, 2.1, .24, size=12,
                  color=RGBColor(159, 224, 183), bold=True, font=FONT_DATA, margin=0)
    for i, (name, sub) in enumerate([("Evidence", "local facts"), ("WHO", "public guidance"),
                                     ("UN-Habitat", "urban guidance")]):
        v2.add_native_card(s, 9.88, 2.80 + i * 1.05, 2.75, .84, name, sub,
                           GREEN, dark=True, title_size=15, body_size=11)
    base.add_text(s, "Contribution points determine PRIORITY, not intervention effectiveness.",
                  .72, 6.31, 11.88, .42, size=16, color=CORAL, bold=True,
                  font=FONT_DATA, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
                  fill=NAVY_2, line=RGBColor(54, 80, 104), radius=True, margin=.04)
    base.set_notes(s, "这是 HeatSafe 的核心创新。Top-1 的加权贡献决定行动排序：先缓解热暴露，再管理人口暴露，再保护脆弱人群。33.6 分解释排序，不代表干预后的风险下降。")

    # 12 Spatial results
    s = new(12, 4, "RESULTS", context="map")
    add_title(s, 4, "315 个陆地格网呈现出明显的空间风险差异",
              "空间分布、统计分布与热点阈值在同一页对应。", section_open=True)
    v2.add_heat_grid(s, grids, .67, 2.18, .19, selected=True)
    base.add_text(s, "Top-1 · Risk 90.2", 2.35, 5.42, 1.72, .32, size=11,
                  color=WHITE, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER,
                  valign=MSO_ANCHOR.MIDDLE, fill=CORAL, radius=True, margin=.02)
    base.add_text(s, "水域单独排除", .72, 6.23, 1.45, .22, size=11,
                  color=WATER, bold=True, margin=0)
    v2.add_risk_distribution(s, data, 5.02, 2.22, 7.50, 3.28)
    # P90=77.5 belongs at the high end of the 70-80 histogram bin.
    p90_x = 5.02 + 7.50 * .57
    base.add_line(s, p90_x, 2.68, p90_x, 5.40, ORANGE, 1.4)
    base.add_text(s, "P90 77.5", p90_x - .48, 2.35, .96, .25, size=9.5,
                  color=ORANGE, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER,
                  fill=WHITE, line=ORANGE, radius=True, margin=.02)
    v2.add_number(s, f"{stats['risk_median']:.1f}", "Median", 5.25, 5.72, 1.55, NAVY, size=23)
    v2.add_number(s, f"{stats['risk_p90']:.1f}", "P90", 8.05, 5.72, 1.55, ORANGE, size=23)
    v2.add_number(s, f"{stats['risk_max']:.1f}", "Maximum", 10.75, 5.72, 1.55, CORAL, size=23)
    base.set_notes(s, "成果首先体现在空间差异。315 个陆地格网的风险中位数为 53.5，P90 为 77.5，最高值为 90.2；水域保持独立灰蓝，不参与风险排名。")

    # 13 Top-1 result
    s = new(13, 4, "RESULTS")
    add_title(s, 4, "Top-1 高风险格网可以被完整解释",
              "总分、环境上下文、人口结构与四项贡献均来自冻结数据。")
    v2.add_contribution_chart(s, .68, 2.30, 6.70, 3.75)
    base.add_text(s, top["grid_id"], 7.70, 2.25, 4.90, .22, size=10,
                  color=NAVY, bold=True, font=FONT_DATA, margin=0)
    metrics = [
        (f"{top['risk_score']:.1f}", "Risk", CORAL),
        ("100%", "Percentile", NAVY),
        (f"{top['population_total']:,.0f}", "Population", NAVY),
        (f"{top['lst_median_c']:.1f}°C", "Median LST", ORANGE),
        (f"{100*top['green_fraction_land']:.1f}%", "Green fraction", GREEN),
        (f"{100*top['elderly_share']:.1f}%", "Older adults 65+", GREEN),
        (f"{100*top['child_share']:.1f}%", "Children 0–14", WATER),
    ]
    for i, (value, label, color) in enumerate(metrics):
        cols = 2
        x = 7.72 + (i % cols) * 2.35
        y = 2.78 + (i // cols) * .91
        v2.add_number(s, value, label, x, y, 2.05, color,
                      size=25 if i < 2 else 18)
    base.add_text(s, "最大加权贡献项为 Hazard 33.6 pts；该结果不表示因果驱动。",
                  .72, 6.35, 11.90, .38, size=16, color=CORAL, bold=True,
                  align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
                  fill=PALE_CORAL, radius=True, margin=.04)
    base.set_notes(s, "第一名格网风险为 90.2，人口约 1,589，LST 中位数 51.2 摄氏度。Hazard 的加权贡献最高，但这只是模型分解，不应解释为因果驱动。")

    # 14 Top-10 hotspots
    s = new(14, 4, "RESULTS", context="map")
    add_title(s, 4, "HeatSafe 可以直接识别治理优先热点",
              "Top-10 地图高亮与排名图全部由冻结 artifact 生成。")
    add_top10_heat_grid(s, grids, stats["top_10_hotspots"], .62, 2.30, .195)
    base.add_text(s, "Top-1", .67, 6.39, 1.05, .28, size=10, color=WHITE,
                  bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER,
                  valign=MSO_ANCHOR.MIDDLE, fill=CORAL, radius=True, margin=.02)
    base.add_text(s, "Top 2–10", 1.90, 6.39, 1.22, .28, size=10, color=NAVY,
                  bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER,
                  valign=MSO_ANCHOR.MIDDLE, fill=WHITE, line=NAVY, radius=True, margin=.02)
    add_top10_chart(s, top_rows, 4.78, 2.18, 7.72, 4.38)
    base.add_text(s, "Rank + Grid  ·  Population", 5.12, 6.55, 3.20, .18,
                  size=8.5, color=MUTED, font=FONT_DATA, margin=0)
    base.add_text(s, "Risk score", 10.75, 6.55, 1.45, .18, size=8.5,
                  color=MUTED, font=FONT_DATA, align=PP_ALIGN.RIGHT, margin=0)
    base.set_notes(s, "Top-10 结果同时落在地图和排名图上。第一名为 R16-C13，风险 90.2；其余热点集中在邻近高风险格网，图中同时保留每个格网的人口规模。")

    # 15 Product outcome
    s = new(15, 4, "RESULTS")
    add_title(s, 4, "从分析结果走向可交互的城市高温治理平台",
              "地图、选中格网、决策 Agent 与 Action Cards 已进入同一产品闭环。")
    base.add_picture(s, ASSETS / "platform_overview.png", .62, 2.22, 8.10, 4.50, line=LINE)
    panels = [
        ("SELECTED GRID  ·  90.2 RISK", ASSETS / "selected_grid.png", CORAL),
        ("DECISION AGENT  ·  EVIDENCE", ASSETS / "agent_panel.png", GREEN),
        ("ACTION CARD  ·  PRIORITY 1", ASSETS / "action_panel.png", ORANGE),
    ]
    for i, (label, path, color) in enumerate(panels):
        y = 2.22 + i * 1.50
        base.add_picture(s, path, 9.00, y, 3.55, 1.16, line=LINE)
        base.add_text(s, label, 9.02, y + 1.18, 3.48, .18, size=8.7, color=color,
                      bold=True, font=FONT_DATA, align=PP_ALIGN.LEFT,
                      valign=MSO_ANCHOR.MIDDLE, margin=0)
    base.add_text(s, "REAL PRODUCT EVIDENCE", .82, 6.84, 2.55, .18, size=8.5,
                  color=GREEN, bold=True, font=FONT_DATA, margin=0)
    base.add_text(s, "地图 → Agent → Action", 5.10, 6.82, 3.25, .20, size=10.5,
                  color=NAVY, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
    base.set_notes(s, "这一页回答评委最关心的问题：我们到底做出了什么。左侧是可交互平台主界面，右侧三个局部放大分别锁定 90.2 Risk、Agent Evidence 和 Priority 1 Action Card。")

    # 16 Verification
    s = new(16, 4, "RESULTS")
    add_title(s, 4, "结果可信，系统同样可验证",
              "三项可信保障是主角；工程数字用于证明路径稳定，不等于科学模型准确率。")
    assurances = [
        ("EVIDENCE BINDING", "关键字段绑定到 request-local Evidence ID", GREEN),
        ("FAIL-CLOSED BOUNDARY", "不支持的效果数值与因果 claims 被拒绝", CORAL),
        ("FROZEN SCIENCE", "科学数据与公式冻结\n风险结果与行动优先级未改动", WATER),
    ]
    for i, (title, body, color) in enumerate(assurances):
        x = .72 + i * 4.15
        base.add_text(s, "", x, 2.38, 3.72, 1.36, fill=WHITE, line=color,
                      radius=True, margin=0)
        base.add_text(s, title, x + .18, 2.62, 3.36, .22, size=12.2,
                      color=color, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
        base.add_text(s, body, x + .28, 3.06, 3.16, .43, size=13.2,
                      color=NAVY, bold=True, align=PP_ALIGN.CENTER,
                      valign=MSO_ANCHOR.MIDDLE, margin=0)
    proof_items = [
        ("425 / 425", "Backend", GREEN),
        ("32 / 32", "Frontend", GREEN),
        ("50 / 50", "Offline Agent", GREEN),
        ("0", "Invalid Evidence", GREEN),
        ("0", "Unsupported numeric", GREEN),
    ]
    for i, (value, label, color) in enumerate(proof_items):
        x = .72 + i * 2.49
        base.add_text(s, "", x, 4.25, 2.17, .86, fill=PALE_GREEN, line=LINE,
                      radius=True, margin=0)
        base.add_text(s, value, x + .10, 4.39, 1.97, .27, size=19,
                      color=color, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
        base.add_text(s, label, x + .10, 4.77, 1.97, .18, size=9.3,
                      color=NAVY, bold=True, font=FONT_DATA, align=PP_ALIGN.CENTER, margin=0)
    base.add_text(s, "KNOWN LIMITATION  ·  Historical unseen-language planning holdout: 12 / 18",
                  .82, 5.65, 6.45, .23, size=10.5, color=CORAL, bold=True,
                  font=FONT_DATA, margin=0)
    base.add_text(s, "Agent 未见自然语言 planning 泛化边界被原样保留；这不是科学模型准确率。",
                  .82, 6.02, 9.90, .32, size=14.5, color=NAVY, bold=True, margin=0)
    base.add_text(s, "Engineering verification ≠ scientific model accuracy",
                  .82, 6.53, 5.60, .21, size=11.5, color=MUTED, font=FONT_DATA, margin=0)
    base.set_notes(s, "这一页先强调三项可信保障：Evidence Binding、Fail-Closed Boundary 和 Frozen Science。425/425、32/32、50/50 以及两个零值是工程路径证据。历史未见语言 planning holdout 仍为 12/18，放在已知边界区域原样披露，它不是科学模型准确率。")

    # 17 Practical value by user
    s = new(17, 5, "PRACTICAL VALUE")
    add_title(s, 5, "谁来用 HeatSafe？治理角色各有明确决策价值",
              "同一套 Evidence 为不同治理角色提供各自需要的决策视角。", section_open=True)
    users = [
        ("城市管理者", "知道哪里先治理", "CITY MANAGER", CORAL, "city"),
        ("公共卫生部门", "识别高暴露与脆弱人群", "PUBLIC HEALTH", GREEN, "vulnerability"),
        ("城市规划部门", "理解绿地、热环境与空间不均衡", "URBAN PLANNING", WATER, "green_space"),
        ("社区治理部门", "获得有依据的行动优先级", "COMMUNITY", ORANGE, "action"),
    ]
    for i, (name, value, en, color, icon) in enumerate(users):
        x = .70 + i * 3.12
        base.add_text(s, "", x, 2.52, 2.78, 3.25, fill=WHITE, line=LINE,
                      radius=True, margin=0)
        base.add_picture(s, IDENTITY / f"05_icons/{icon}.png", x + .24, 2.78, .62, .62, line=None)
        base.add_text(s, en, x + 1.03, 2.82, 1.48, .22, size=8.5, color=color,
                      bold=True, font=FONT_DATA, align=PP_ALIGN.RIGHT, margin=0)
        base.add_text(s, name, x + .24, 3.75, 2.30, .40, size=19, color=NAVY,
                      bold=True, margin=0)
        base.add_text(s, value, x + .24, 4.52, 2.30, .72, size=15, color=MUTED,
                      bold=True, margin=0)
        base.add_text(s, "", x + .24, 5.42, 1.15, .07, fill=color, margin=0)
    base.add_text(s, "从“看见风险”到“形成有依据的治理顺序”",
                  2.52, 6.23, 8.30, .38, size=19, color=CORAL, bold=True,
                  align=PP_ALIGN.CENTER, margin=0)
    base.set_notes(s, "HeatSafe 的实际价值因治理角色而不同：管理者看优先区域，公共卫生部门看暴露和脆弱人群，规划部门看绿地与空间差异，社区部门看可执行的行动顺序。")

    # 18 SDG mapping
    s = new(18, 5, "PRACTICAL VALUE")
    add_title(s, 5, "对 SDG 的价值，落在具体的城市热治理上",
              "每项映射都落到具体的风险信息或治理使用场景。")
    sdgs = [
        (3, "健康与福祉", "识别脆弱人群\n支持高温健康保护"),
        (10, "减少不平等", "揭示空间差异\n与脆弱暴露"),
        (11, "可持续城市和社区", "支持城市热韧性\n治理优先级"),
        (13, "气候行动", "为高温适应行动\n提供证据链"),
    ]
    for i, (code, zh, mapping) in enumerate(sdgs):
        x = .68 + i * 3.14
        base.add_picture(s, IDENTITY / f"09_sdg/E_SDG_Icons-{code:02d}_official.jpg",
                         x, 2.32, 1.35, 1.35, line=None)
        base.add_text(s, f"SDG {code}", x + 1.55, 2.38, 1.18, .24, size=11,
                      color=GREEN, bold=True, font=FONT_DATA, margin=0)
        base.add_text(s, zh, x + 1.55, 2.82, 1.25, .62, size=16, color=NAVY,
                      bold=True, margin=0)
        base.add_text(s, "", x, 3.97, 2.80, 1.72, fill=WHITE, line=LINE,
                      radius=True, margin=0)
        base.add_text(s, mapping, x + .20, 4.27, 2.40, .91, size=14.5,
                      color=NAVY, bold=True, align=PP_ALIGN.CENTER,
                      valign=MSO_ANCHOR.MIDDLE, margin=0)
    base.add_text(s, "SDG 是国际价值映射；本地治理优先级仍由 HeatSafe Evidence 决定。",
                  1.42, 6.30, 10.40, .37, size=16, color=CORAL, bold=True,
                  align=PP_ALIGN.CENTER, margin=0)
    base.set_notes(s, "HeatSafe 与 SDG 3、10、11 和 13 的关系是具体的：保护脆弱人群、识别空间不平等、提升城市韧性，并支持有证据的高温适应行动。")

    # 19 Transfer path and future
    s = new(19, 5, "PRACTICAL VALUE", context="data")
    add_title(s, 5, "如何扩展？同一套可信架构迁移到更多城市",
              "迁移需要新的 AOI、当地公开数据、质量检查与地方治理依据。")
    base.add_text(s, "TRANSFERABLE ARCHITECTURE", .72, 2.28, 2.90, .24, size=10.5,
                  color=GREEN, bold=True, font=FONT_DATA, margin=0)
    path = [
        ("CHANGE AOI", "分析区域"), ("LOCAL OPEN DATA", "本地公开数据"),
        ("H / E / V / A", "风险诊断"), ("GROUNDED AGENT", "Evidence 约束"),
        ("LOCAL GUIDANCE", "地方依据"), ("ACTION", "优先行动"),
    ]
    for i, (name, sub) in enumerate(path):
        x = .70 + i * 2.08
        v2.add_step(s, x, 2.72, 1.72, name.replace(" ", "\n", 1), sub,
                    f"{i+1}", GREEN if i >= 3 else WATER)
        if i < len(path) - 1:
            v2.add_arrow(s, x + 1.74, 3.00, .25, CORAL)
    base.add_text(s, "具备迁移路径  ≠  已经验证全国或全球城市",
                  2.55, 4.18, 8.25, .48, size=20, color=CORAL, bold=True,
                  align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
                  fill=PALE_CORAL, radius=True, margin=.05)
    futures = ["更长时间序列", "更精细人口与设施数据", "地方公共卫生 guidance", "更多城市验证"]
    for i, item in enumerate(futures):
        x = .78 + i * 3.07
        base.add_text(s, f"0{i+1}", x, 5.30, .42, .28, size=11, color=GREEN,
                      bold=True, font=FONT_DATA, margin=0)
        base.add_text(s, item, x + .52, 5.27, 2.25, .38, size=14.5,
                      color=NAVY, bold=True, margin=0)
    base.add_text(s, "当前边界：相对风险 · 不预测干预效果或死亡概率 · 不作因果解释",
                  .82, 6.32, 11.70, .31, size=14, color=MUTED, bold=True,
                  align=PP_ALIGN.CENTER, margin=0)
    base.set_notes(s, "架构可以通过更换 AOI、公开数据和地方 guidance 迁移，但迁移路径不等于已经完成全国验证。下一步包括时间序列、设施数据、地方公共卫生依据和多城市验证。")

    # 20 Closing
    s = prs.slides.add_slide(blank)
    v2.add_bg(s, dark=True)
    v2.add_mark_b(s, .72, 1.18, 1.60, dark=True)
    base.add_text(s, "热韧智行", 1.52, 1.31, 2.35, .34, size=18,
                  color=RGBColor(159, 224, 183), bold=True, margin=0)
    base.add_text(s, "HeatSafe 2030", .72, 2.20, 6.40, .72, size=42,
                  color=WHITE, bold=True, margin=0)
    base.add_text(s, "看见热风险，\n行动有依据。", .72, 3.18, 5.65, 1.28,
                  size=34, color=CORAL, bold=True, margin=0)
    base.add_text(s, "See the heat risk.\nAct on evidence.", .76, 4.80, 4.90, .75,
                  size=20, color=RGBColor(199, 212, 224), font=FONT_DATA, margin=0)
    v2.add_heat_grid(s, grids, 8.35, 1.35, .19, selected=True)
    base.add_text(s, "DATA  →  DIAGNOSIS  →  EXPLANATION", 8.35, 5.42, 3.85, .22,
                  size=9.5, color=GREEN, bold=True, font=FONT_DATA,
                  align=PP_ALIGN.CENTER, margin=0)
    base.add_text(s, "PRIORITY  →  ACTION  →  EVIDENCE", 8.35, 5.83, 3.85, .22,
                  size=9.5, color=CORAL, bold=True, font=FONT_DATA,
                  align=PP_ALIGN.CENTER, margin=0)
    base.add_text(s, "2026 联合国数据马拉松中国赛", .76, 6.72, 3.90, .22,
                  size=12.5, color=RGBColor(199, 212, 224), margin=0)
    base.set_notes(s, "最后回到一句话：真实数据告诉我们哪里优先，可信智能体解释为什么优先，并把 Evidence 转化为行动。HeatSafe 2030，看见热风险，行动有依据。")

    prs.core_properties.title = "热韧智行 · HeatSafe 2030 Championship Deck FINAL"
    prs.core_properties.subject = "2026 联合国数据马拉松中国赛 · 五章式正式竞赛汇报"
    prs.core_properties.author = "热韧智行"
    prs.core_properties.comments = "Generated by scripts/build_championship_ppt_final.py; frozen science and product behavior unchanged."
    prs.save(OUT)
    print(json.dumps({
        "pptx": str(OUT),
        "slides": len(prs.slides),
        "notes": sum(bool(slide.notes_slide.notes_text_frame.text.strip()) for slide in prs.slides),
        "source_data_sha256": hashlib.sha256(DATA_PATH.read_bytes()).hexdigest(),
        "five_sections": SECTION_ZH,
        "appendix_section": False,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    build_deck()
