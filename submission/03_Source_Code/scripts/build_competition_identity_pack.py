#!/usr/bin/env python3
"""Build the HeatSafe 2030 competition visual identity asset pack.

This script only writes presentation assets. It reads the frozen HeatSafe
analysis artifact and existing official branding files; it never edits the
competition PowerPoint, application code, Agent behavior, or science data.
"""

from __future__ import annotations

import base64
import hashlib
import html
import json
import math
import os
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
PACK = REPORTS / "ppt_assets/competition_identity_v1"
OFFICIAL = REPORTS / "ppt_assets/official_branding"
DATA = ROOT / "data/processed/analysis/heatsafe_demo_v1_2026.json"
SDG_TMP = {3: Path("/tmp/E_SDG_Icons-03.jpg"), 10: Path("/tmp/E_SDG_Icons-10.jpg"),
           11: Path("/tmp/E_SDG_Icons-11.jpg"), 13: Path("/tmp/E_SDG_Icons-13.jpg")}
SDG_CACHE = OFFICIAL / "SDG/original"

W, H = 1600, 900
NAVY = "#07162A"
NAVY_2 = "#102A43"
CORAL = "#E8533F"
ORANGE = "#F29D38"
GREEN = "#27AE60"
WATER = "#8496AA"
LIGHT = "#F5F7F9"
WHITE = "#FFFFFF"
INK = "#152538"
MUTED = "#5A6C7E"
LINE = "#D7E0EA"
PALE_CORAL = "#FFF1ED"
PALE_GREEN = "#E8F7EF"
PALE_BLUE = "#E8EFF6"
FONT = "Microsoft YaHei, Noto Sans CJK SC, sans-serif"
MONO = "Aptos Mono, Consolas, monospace"

DIRS = [
    "00_brand", "01_cover", "02_toc", "03_section_dividers", "04_backgrounds",
    "05_icons", "06_data_pipeline", "07_agent_architecture", "08_action_intelligence",
    "09_sdg", "10_maps", "11_charts", "12_decorative", "13_templates", "14_contact_sheet",
]


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def setup_fontconfig() -> None:
    root = Path("/tmp/heatsafe_identity_fontconfig")
    root.mkdir(parents=True, exist_ok=True)
    (root / "cache").mkdir(exist_ok=True)
    config = root / "fonts.conf"
    config.write_text(
        "<?xml version='1.0'?>\n<!DOCTYPE fontconfig SYSTEM 'fonts.dtd'>\n"
        "<fontconfig><dir>/usr/share/fonts</dir><dir>/mnt/c/Windows/Fonts</dir>"
        f"<cachedir>{root / 'cache'}</cachedir></fontconfig>\n",
        encoding="utf-8",
    )
    os.environ["FONTCONFIG_FILE"] = str(config)


def svg_doc(body: str, *, width: int = W, height: int = H, title: str = "HeatSafe 2030") -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<title>{esc(title)}</title>
<defs>
  <filter id="shadow" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="10" stdDeviation="14" flood-color="#07162A" flood-opacity=".12"/></filter>
  <linearGradient id="heat" x1="0" x2="1"><stop stop-color="#FFF8DA"/><stop offset=".5" stop-color="#FAC262"/><stop offset=".7" stop-color="#F08937"/><stop offset=".85" stop-color="#DE4433"/><stop offset="1" stop-color="#771824"/></linearGradient>
  <pattern id="grid" width="50" height="50" patternUnits="userSpaceOnUse"><path d="M50 0H0V50" fill="none" stroke="#8496AA" stroke-width="1" opacity=".18"/></pattern>
</defs>
<style>
text{{font-family:{FONT};letter-spacing:0}} .mono{{font-family:{MONO}}}
.k{{font-size:15px;font-weight:700;letter-spacing:2px}} .h1{{font-size:58px;font-weight:700}}
.h2{{font-size:38px;font-weight:700}} .h3{{font-size:25px;font-weight:700}}
.body{{font-size:21px}} .small{{font-size:16px}} .tiny{{font-size:13px}}
.mono{{font-family:Arial, Microsoft YaHei, Noto Sans CJK SC, sans-serif}}
</style>{body}</svg>'''


def write_svg(path: Path, body: str, *, title: str = "HeatSafe 2030", width: int = W, height: int = H) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg_doc(body, width=width, height=height, title=title), encoding="utf-8")


def render_svg(svg_path: Path, png_path: Path | None = None, *, out_width: int | None = None) -> Path:
    import cairosvg
    png_path = png_path or svg_path.with_suffix(".png")
    png_path.parent.mkdir(parents=True, exist_ok=True)
    cairosvg.svg2png(url=str(svg_path), write_to=str(png_path), output_width=out_width)
    return png_path


def embedded(path: Path) -> str:
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def text(x: float, y: float, value: object, cls: str = "body", fill: str = INK,
         anchor: str = "start", weight: int | None = None, opacity: float = 1) -> str:
    style = f' font-weight="{weight}"' if weight else ""
    return f'<text x="{x}" y="{y}" class="{cls}" fill="{fill}" text-anchor="{anchor}" opacity="{opacity}"{style}>{esc(value)}</text>'


def multiline(x: float, y: float, lines: list[str], size: int = 20, fill: str = INK,
              line_height: int = 30, weight: int = 400, anchor: str = "start") -> str:
    tspans = "".join(f'<tspan x="{x}" dy="{0 if i == 0 else line_height}">{esc(v)}</tspan>' for i, v in enumerate(lines))
    return f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{tspans}</text>'


def rect(x: float, y: float, w: float, h: float, fill: str = WHITE, stroke: str = "none",
         radius: float = 0, sw: float = 1, opacity: float = 1) -> str:
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{opacity}"/>'


def line(x1: float, y1: float, x2: float, y2: float, stroke: str = LINE, sw: float = 2,
         opacity: float = 1, dash: str | None = None) -> str:
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}" opacity="{opacity}"{d}/>'


def circle(cx: float, cy: float, r: float, fill: str = WHITE, stroke: str = "none", sw: float = 1) -> str:
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def arrow(x1: float, y: float, x2: float, color: str = CORAL) -> str:
    return line(x1, y, x2, y, color, 3) + f'<path d="M{x2-12} {y-8}L{x2} {y}L{x2-12} {y+8}" fill="none" stroke="{color}" stroke-width="3"/>'


def varrow(x: float, y1: float, y2: float, color: str = CORAL) -> str:
    return line(x, y1, x, y2, color, 3) + f'<path d="M{x-8} {y2-12}L{x} {y2}L{x+8} {y2-12}" fill="none" stroke="{color}" stroke-width="3"/>'


def left_arrow(x1: float, y: float, x2: float, color: str = CORAL) -> str:
    return line(x1, y, x2, y, color, 3) + f'<path d="M{x2+12} {y-8}L{x2} {y}L{x2+12} {y+8}" fill="none" stroke="{color}" stroke-width="3"/>'


def header(section: str, current: int | None = None, *, dark: bool = False) -> str:
    color = WHITE if dark else NAVY
    muted = "#C7D4E0" if dark else MUTED
    names = ["BACKGROUND", "DATA & METHOD", "RISK", "ACTION", "IMPACT"]
    out = text(72, 54, "热韧智行  ·  HeatSafe 2030", "small", color, weight=700)
    for i, name in enumerate(names, 1):
        x = 760 + (i - 1) * 145
        c = CORAL if i == current else muted
        out += text(x, 54, f"0{i} {name}", "tiny", c, anchor="middle", weight=700 if i == current else 400)
        if i == current:
            out += rect(x - 53, 67, 106, 3, CORAL)
    out += line(72, 82, 1528, 82, "#FFFFFF" if dark else LINE, 1, .35 if dark else 1)
    return out


def footer(page: str = "VISUAL IDENTITY V1", *, dark: bool = False) -> str:
    c = "#C7D4E0" if dark else MUTED
    return line(72, 844, 1528, 844, "#FFFFFF" if dark else LINE, 1, .25 if dark else 1) + text(72, 874, "2026 联合国数据马拉松中国赛", "tiny", c) + text(1528, 874, page, "tiny", c, anchor="end")


def heat_color(v: float) -> str:
    stops = [(0, "#FFF8DA"), (50, "#FAC262"), (70, "#F08937"), (85, "#DE4433"), (100, "#771824")]
    def rgb(h: str) -> tuple[int, int, int]:
        return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if v <= b:
            t = max(0, min(1, (v - a) / (b - a)))
            ra, rb = rgb(ca), rgb(cb)
            return "#" + "".join(f"{round(ra[i] + t * (rb[i] - ra[i])):02X}" for i in range(3))
    return stops[-1][1]


def mini_grid(grids: list[dict], x: float, y: float, cell: float, *, opacity: float = 1,
              selected: str | None = None) -> str:
    out = ""
    for g in grids:
        status = g["analysis_status"]
        fill = WATER if status == "NON_URBAN_WATER" else heat_color(float(g["risk_score"]))
        gx, gy = x + int(g["column"]) * cell, y + int(g["row"]) * cell
        out += rect(gx, gy, cell - .8, cell - .8, fill, opacity=opacity)
        if selected and g["grid_id"] == selected:
            out += rect(gx - 2, gy - 2, cell + 3, cell + 3, "none", WHITE, 1, 3)
    return out


def copy_official_assets() -> dict[str, Path]:
    target = PACK / "00_brand/official_references"
    target.mkdir(parents=True, exist_ok=True)
    files = {
        "UNSD": OFFICIAL / "UNSD/processed/United_Nations_DESA_Statistics_Division_lockup_official.png",
        "GlobalHub": OFFICIAL / "GlobalHub/processed/global_hub_color_on_white_official.jpg",
        "ZhejiangLab": OFFICIAL / "ZhejiangLab/processed/zhejiang_lab_color_transparent_official.png",
    }
    copied = {}
    for name, source in files.items():
        destination = target / source.name
        shutil.copy2(source, destination)
        copied[name] = destination
    manifest = {
        "purpose": "Organizer identity references; independent objects in the future deck",
        "team": "热韧智行",
        "project": "HeatSafe 2030",
        "event_logo": "NOT_FOUND_DO_NOT_INVENT",
        "assets": {k: {"path": str(v.relative_to(ROOT)), "sha256": hashlib.sha256(v.read_bytes()).hexdigest()} for k, v in copied.items()},
        "upstream_manifest": str((OFFICIAL / "official_branding_manifest.json").relative_to(ROOT)),
    }
    (PACK / "00_brand/official_branding_references.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return copied


def make_brand_marks(grids: list[dict]) -> list[Path]:
    bodies = []
    # A: a protected urban grid, deliberately not an institutional emblem.
    a = rect(0, 0, W, H, LIGHT) + header("PROJECT MARK OPTIONS")
    a += text(100, 166, "A · HEAT GRID + SHIELD", "k", CORAL)
    a += '<path d="M280 250L430 300V455C430 565 365 635 280 682C195 635 130 565 130 455V300Z" fill="#07162A"/>'
    for r in range(4):
        for c in range(4):
            a += rect(190 + c * 45, 344 + r * 45, 34, 34, heat_color(38 + r * 12 + c * 5), radius=3)
    a += text(520, 370, "热韧智行", "h1", NAVY, weight=700)
    a += text(522, 430, "HeatSafe 2030", "h2", CORAL, weight=700)
    a += text(522, 493, "城市高温韧性诊断与行动决策平台", "body", MUTED)
    a += text(522, 565, "HeatSafe Project Mark · 非官方赛事标识", "small", GREEN, weight=700)
    a += footer()
    bodies.append(("project_mark_A_heat_grid_shield", a))
    # B: urban cells and a temperature signal.
    b = rect(0, 0, W, H, WHITE) + header("PROJECT MARK OPTIONS")
    b += text(100, 166, "B · URBAN GRID + TEMPERATURE SIGNAL", "k", CORAL)
    for i, (xx, yy, hh) in enumerate([(135, 530, 210), (230, 455, 285), (325, 365, 375), (420, 485, 255)]):
        b += rect(xx, yy, 68, hh, NAVY if i != 2 else CORAL, radius=5)
        b += rect(xx + 14, yy + 24, 15, 15, WHITE, radius=2, opacity=.8)
        b += rect(xx + 39, yy + 24, 15, 15, WHITE, radius=2, opacity=.8)
    b += '<path d="M120 330C190 260 250 390 320 300S455 315 500 230" fill="none" stroke="#E8533F" stroke-width="16" stroke-linecap="round"/>'
    b += circle(500, 230, 22, CORAL)
    b += text(585, 370, "热韧智行", "h1", NAVY, weight=700)
    b += text(587, 430, "HeatSafe 2030", "h2", CORAL, weight=700)
    b += text(587, 500, "Data → Risk → Action → Evidence", "body mono", GREEN, weight=700)
    b += text(587, 565, "HeatSafe Project Mark · 非官方赛事标识", "small", MUTED)
    b += footer()
    bodies.append(("project_mark_B_urban_signal", b))
    # C: geometric H/S monogram.
    c = rect(0, 0, W, H, NAVY) + header("PROJECT MARK OPTIONS", dark=True)
    c += text(100, 166, "C · H / S GEOMETRIC MONOGRAM", "k", "#C7D4E0")
    c += '<path d="M145 280H225V400H355V280H435V620H355V480H225V620H145Z" fill="#FFFFFF"/>'
    c += '<path d="M205 350H420C470 350 495 385 495 425C495 465 470 500 420 500H205C175 500 160 520 160 545C160 570 175 590 205 590H470" fill="none" stroke="#E8533F" stroke-width="38" stroke-linecap="square"/>'
    c += text(580, 365, "热韧智行", "h1", WHITE, weight=700)
    c += text(582, 430, "HeatSafe 2030", "h2", CORAL, weight=700)
    c += text(582, 500, "See the heat risk. Act on evidence.", "body", "#C7D4E0")
    c += text(582, 565, "HeatSafe Project Mark · 非官方赛事标识", "small", "#9FE0B7", weight=700)
    c += footer(dark=True)
    bodies.append(("project_mark_C_HS_monogram", c))
    paths = []
    for name, body in bodies:
        path = PACK / f"00_brand/{name}.svg"
        write_svg(path, body, title=name)
        render_svg(path)
        paths.append(path)
    return paths


def make_covers(grids: list[dict], logos: dict[str, Path]) -> list[Path]:
    paths = []
    # Cover A: data-first dark stage.
    body = rect(0, 0, W, H, NAVY) + rect(0, 0, W, H, "url(#grid)")
    body += mini_grid(grids, 1040, 145, 23, opacity=.92, selected="M4B-R-5EEC8B7710-G-R16-C13")
    body += rect(0, 0, W, 95, WHITE)
    x = 70
    dims = {"UNSD": (410, 60), "GlobalHub": (315, 58), "ZhejiangLab": (175, 58)}
    for name in ("UNSD", "GlobalHub", "ZhejiangLab"):
        ww, hh = dims[name]
        body += f'<image href="{embedded(logos[name])}" x="{x}" y="18" width="{ww}" height="{hh}" preserveAspectRatio="xMidYMid meet"/>'
        x += ww + 36
    body += text(72, 190, "热韧智行", "k", "#9FE0B7", weight=700)
    body += text(72, 285, "HeatSafe 2030", "h1", WHITE, weight=700)
    body += text(72, 360, "看见热风险，行动有依据。", "h2", CORAL, weight=700)
    body += text(72, 418, "See the heat risk. Act on evidence.", "body", "#C7D4E0")
    body += multiline(72, 520, ["面向城市极端高温韧性的", "智能风险诊断与行动决策平台"], 25, WHITE, 42, 700)
    body += text(72, 760, "2026 联合国数据马拉松中国赛", "body", "#C7D4E0")
    body += text(1528, 842, "REAL PUBLIC DATA  ·  GROUNDED AI  ·  ACTION INTELLIGENCE", "tiny mono", "#9FE0B7", anchor="end")
    paths.append(_write_named("01_cover", "cover_A_data_stage", body))

    # Cover B: editorial, clean, official header retained.
    body = rect(0, 0, W, H, LIGHT) + rect(0, 0, W, 110, WHITE)
    body += rect(0, 110, 18, 790, CORAL) + rect(18, 110, 7, 790, GREEN)
    x = 64
    for name in ("UNSD", "GlobalHub", "ZhejiangLab"):
        ww, hh = dims[name]
        body += f'<image href="{embedded(logos[name])}" x="{x}" y="20" width="{ww}" height="{hh}" preserveAspectRatio="xMidYMid meet"/>'
        x += ww + 32
    body += text(86, 195, "热韧智行", "k", GREEN, weight=700)
    body += multiline(86, 330, ["看见热风险，", "行动有依据。"], 64, NAVY, 82, 700)
    body += text(90, 530, "HeatSafe 2030", "h2", CORAL, weight=700)
    body += text(90, 585, "Urban Heat Resilience Diagnosis & Action Intelligence Platform", "small", MUTED)
    body += mini_grid(grids, 1075, 235, 20, opacity=.95)
    body += rect(1025, 185, 500, 500, "none", LINE, 8, 2)
    body += text(1050, 740, "5 km × 5 km  ·  250 m GRID", "small mono", NAVY, weight=700)
    body += text(1510, 842, "2026 联合国数据马拉松中国赛", "small", MUTED, anchor="end")
    paths.append(_write_named("01_cover", "cover_B_editorial", body))

    # Cover C: evidence chain as the hero.
    body = rect(0, 0, W, H, NAVY) + '<path d="M0 720C350 590 530 740 820 610S1310 410 1600 560V900H0Z" fill="#102A43"/>'
    body += rect(0, 0, W, 96, WHITE)
    x = 64
    for name in ("UNSD", "GlobalHub", "ZhejiangLab"):
        ww, hh = dims[name]
        body += f'<image href="{embedded(logos[name])}" x="{x}" y="18" width="{ww}" height="{hh}" preserveAspectRatio="xMidYMid meet"/>'
        x += ww + 32
    body += text(70, 198, "热韧智行  ·  HEATSAFE 2030", "k", "#9FE0B7", weight=700)
    body += text(70, 302, "看见热风险，行动有依据。", "h1", WHITE, weight=700)
    body += text(72, 372, "See the heat risk. Act on evidence.", "h3", CORAL, weight=700)
    nodes = [("DATA", "公开数据"), ("RISK", "风险诊断"), ("AGENT", "智能解释"), ("ACTION", "行动优先"), ("EVIDENCE", "可追溯")]
    for i, (a, b) in enumerate(nodes):
        xx = 90 + i * 290
        body += circle(xx + 75, 610, 72, "#102A43", CORAL if i in (1, 3) else GREEN, 4)
        body += text(xx + 75, 603, a, "small mono", WHITE, anchor="middle", weight=700)
        body += text(xx + 75, 635, b, "tiny", "#C7D4E0", anchor="middle")
        if i < 4:
            body += arrow(xx + 155, 610, xx + 265, CORAL)
    body += text(72, 830, "面向城市极端高温韧性的智能风险诊断与行动决策平台", "body", "#C7D4E0")
    body += text(1528, 830, "2026 联合国数据马拉松中国赛", "small", "#C7D4E0", anchor="end")
    paths.append(_write_named("01_cover", "cover_C_evidence_chain", body))
    return paths


def _write_named(folder: str, name: str, body: str, *, render: bool = True) -> Path:
    path = PACK / folder / f"{name}.svg"
    write_svg(path, body, title=name)
    if render:
        render_svg(path)
    return path


def make_tocs() -> list[Path]:
    chapters = [("01", "背景与问题", "BACKGROUND & CHALLENGE"), ("02", "数据与方法", "DATA & METHODOLOGY"),
                ("03", "智能诊断", "RISK INTELLIGENCE"), ("04", "行动决策", "ACTION INTELLIGENCE"),
                ("05", "价值与展望", "IMPACT & OUTLOOK")]
    body = rect(0, 0, W, H, LIGHT) + header("CONTENTS")
    body += text(72, 170, "汇报目录", "h1", NAVY, weight=700) + text(74, 220, "CONTENTS", "k", CORAL, weight=700)
    body += line(115, 480, 1485, 480, LINE, 6)
    for i, (n, zh, en) in enumerate(chapters):
        x = 150 + i * 285
        body += circle(x, 480, 54, CORAL if i == 0 else WHITE, CORAL, 4)
        body += text(x, 491, n, "h3 mono", WHITE if i == 0 else NAVY, anchor="middle", weight=700)
        body += text(x, 590, zh, "h3", NAVY, anchor="middle", weight=700)
        body += text(x, 628, en, "tiny", MUTED, anchor="middle")
    body += footer("TOC A · HORIZONTAL PATH")
    a = _write_named("02_toc", "TOC_A_horizontal_five_stage", body)

    body = rect(0, 0, W, H, NAVY) + rect(0, 0, W, H, "url(#grid)") + header("CONTENTS", dark=True)
    body += text(72, 165, "五个章节，一条决策链", "h1", WHITE, weight=700)
    body += text(74, 218, "DATA → DIAGNOSIS → PRIORITY → ACTION → EVIDENCE", "small mono", "#9FE0B7", weight=700)
    for i, (n, zh, en) in enumerate(chapters):
        x = 66 + i * 303
        body += rect(x, 300, 272, 380, "#102A43", "#294A68", 8, 2)
        body += text(x + 24, 365, n, "h2 mono", CORAL if i in (0, 3) else GREEN, weight=700)
        body += text(x + 24, 462, zh, "h3", WHITE, weight=700)
        body += multiline(x + 24, 515, en.split(" & "), 15, "#C7D4E0", 26, 700)
        body += rect(x + 24, 625, 74, 4, CORAL if i == 3 else GREEN)
    body += footer("TOC B · FIVE COLUMN", dark=True)
    b = _write_named("02_toc", "TOC_B_five_column", body)
    return [a, b]


def make_sections(grids: list[dict]) -> list[Path]:
    specs = [
        (1, "背景与问题", "BACKGROUND & CHALLENGE", "城市热风险不只是温度问题", CORAL),
        (2, "数据与方法", "DATA & METHODOLOGY", "公开数据进入可审计的 250 m 空间单元", WATER),
        (3, "智能诊断", "RISK INTELLIGENCE", "风险可定位、可比较、可分解", ORANGE),
        (4, "行动决策", "ACTION INTELLIGENCE", "从 Evidence 走向优先行动", GREEN),
        (5, "价值与展望", "IMPACT & OUTLOOK", "可信、可迁移的城市高温治理架构", CORAL),
    ]
    paths = []
    for n, zh, en, claim, accent in specs:
        body = rect(0, 0, W, H, NAVY) + rect(0, 0, W, H, "url(#grid)") + header(en, n, dark=True)
        body += text(78, 245, f"SECTION 0{n}", "k", "#9FE0B7", weight=700)
        body += text(78, 355, zh, "h1", WHITE, weight=700)
        body += text(80, 418, en, "h3", accent, weight=700)
        body += text(80, 505, claim, "body", "#C7D4E0")
        body += rect(80, 560, 160, 7, accent)
        if n == 1:
            body += '<path d="M1030 630C1090 420 1190 520 1240 320S1430 300 1500 180" fill="none" stroke="#E8533F" stroke-width="18" stroke-linecap="round" opacity=".9"/>'
            for xx, yy in [(1040,620),(1140,500),(1250,395),(1390,290),(1500,180)]: body += circle(xx, yy, 13, CORAL)
        elif n == 2:
            for i, label in enumerate(["WorldPop", "Landsat", "Sentinel-2", "ERA5-Land"]):
                y = 230 + i * 115
                body += rect(1030, y, 320, 72, "#102A43", "#294A68", 7, 2) + text(1190, y + 45, label, "small", WHITE, anchor="middle", weight=700)
                body += arrow(1365, y + 36, 1450, GREEN)
            body += rect(1450, 310, 75, 300, "none", WATER, 5, 3)
        elif n == 3:
            body += mini_grid(grids, 1040, 230, 22, opacity=.94, selected="M4B-R-5EEC8B7710-G-R16-C13")
        elif n == 4:
            for i, (a, c) in enumerate([("EVIDENCE", GREEN), ("PRIORITY", ORANGE), ("ACTION", CORAL)]):
                cy = 270 + i * 155
                body += circle(1260, cy, 66, "#102A43", c, 4) + text(1260, cy + 7, a, "small mono", WHITE, anchor="middle", weight=700)
                if i < 2: body += varrow(1260, cy + 72, cy + 145, c)
        else:
            for i, (code, c) in enumerate([("3", GREEN), ("10", CORAL), ("11", ORANGE), ("13", GREEN)]):
                xx = 1060 + (i % 2) * 220; yy = 275 + (i // 2) * 210
                body += rect(xx, yy, 168, 168, c, radius=6) + text(xx + 84, yy + 104, f"SDG {code}", "h3 mono", WHITE, anchor="middle", weight=700)
        body += footer(f"SECTION 0{n}", dark=True)
        paths.append(_write_named("03_section_dividers", f"section_0{n}_{en.lower().replace(' & ', '_').replace(' ', '_')}", body))
    return paths


def make_backgrounds(grids: list[dict]) -> list[Path]:
    bodies = {
        "background_light_01": rect(0,0,W,H,LIGHT) + rect(0,0,W,H,"url(#grid)") + '<path d="M0 690C360 620 490 770 820 700S1300 500 1600 610V900H0Z" fill="#E8EFF6" opacity=".85"/>' + rect(0,0,18,H,CORAL),
        "background_light_02": rect(0,0,W,H,WHITE) + '<path d="M0 0H640L440 900H0Z" fill="#F5F7F9"/><path d="M1600 0H1320L1450 900H1600Z" fill="#E8F7EF" opacity=".7"/>' + line(70,80,1530,80,LINE,2),
        "background_dark_01": rect(0,0,W,H,NAVY) + rect(0,0,W,H,"url(#grid)") + '<path d="M0 720C380 540 700 820 1050 600S1410 430 1600 510V900H0Z" fill="#102A43"/>' + rect(0,0,14,H,CORAL),
        "background_dark_02": rect(0,0,W,H,NAVY) + ''.join(circle(980+(i%6)*100,180+(i//6)*100,5, GREEN if i%3 else CORAL) + (line(980+(i%6)*100,180+(i//6)*100,1080+(i%6)*70,300+(i//6)*70,"#294A68",2,.55) if i<20 else '') for i in range(24)),
        "background_data_grid": rect(0,0,W,H,LIGHT) + mini_grid(grids, 1060,180,22,opacity=.14) + rect(0,0,W,H,"url(#grid)"),
        "background_map_grid": rect(0,0,W,H,WHITE) + '<path d="M830 120C1070 80 1480 180 1510 410S1350 760 980 800S650 620 740 420S650 160 830 120Z" fill="#E8EFF6" stroke="#8496AA" stroke-width="3" opacity=".58"/>' + ''.join(line(650+i*70,130,780+i*55,810,WATER,1,.17) for i in range(12)) + ''.join(line(690,150+i*60,1510,110+i*64,WATER,1,.17) for i in range(11)),
    }
    paths=[]
    for name, body in bodies.items():
        paths.append(_write_named("04_backgrounds", name, body))
    return paths


ICON_DRAWINGS = {
    "heat_hazard": '<path d="M32 10V39a12 12 0 1 0 8 0V10a4 4 0 0 0-8 0Z"/><path d="M36 19V47"/>',
    "population": '<circle cx="32" cy="20" r="9"/><path d="M15 53c2-14 32-14 34 0"/>',
    "exposure": '<circle cx="32" cy="32" r="8"/><circle cx="32" cy="32" r="20"/><path d="M32 4v8M32 52v8M4 32h8M52 32h8"/>',
    "vulnerability": '<path d="M32 57S9 44 9 25c0-13 17-18 23-7 6-11 23-6 23 7 0 19-23 32-23 32Z"/><path d="M17 33h10l4-9 5 18 4-9h9"/>',
    "older_adults": '<circle cx="29" cy="18" r="8"/><path d="M18 52c0-14 22-16 25-3M45 28v31M45 38h8"/>',
    "children": '<circle cx="32" cy="18" r="8"/><path d="M32 27v17M20 34h24M32 44l-10 14M32 44l10 14"/>',
    "green_space": '<path d="M51 12C26 13 13 26 15 49c23 2 36-11 36-37Z"/><path d="M14 54c9-15 19-24 34-35"/>',
    "adaptive_capacity": '<path d="M32 7l21 8v16c0 14-9 23-21 29C20 54 11 45 11 31V15Z"/><path d="M22 33l7 7 14-17"/>',
    "water": '<path d="M32 7S15 27 15 40a17 17 0 0 0 34 0C49 27 32 7 32 7Z"/><path d="M22 42c4 4 16 4 20 0"/>',
    "lst": '<path d="M30 10v30a11 11 0 1 0 8 0V10a4 4 0 0 0-8 0Z"/><path d="M34 29h4M38 21h7M38 13h4"/>',
    "satellite": '<path d="M22 42l20-20M15 35l14 14M35 15l14 14M9 49l6-14 14 14-14 6ZM35 15l14-6 6 14-6 6Z"/><path d="M43 43c5 0 9 4 9 9M40 50c2 0 4 2 4 4"/>',
    "worldpop": '<circle cx="32" cy="32" r="23"/><path d="M9 32h46M32 9c8 7 11 15 11 23S40 48 32 55c-8-7-11-15-11-23S24 16 32 9Z"/>',
    "landsat": '<circle cx="32" cy="32" r="7"/><path d="M8 26l16-15M40 53l16-15M10 45l14 8M40 11l14 8"/><path d="M9 26l15 27M40 11l15 27"/>',
    "sentinel_2": '<path d="M9 32h46M32 9v46"/><circle cx="32" cy="32" r="20"/><path d="M17 17l30 30M47 17L17 47"/>',
    "era5_land": '<path d="M11 45c6-8 11-11 18-8 5-12 24-9 24 6 7 1 8 12 0 13H17c-9 0-11-8-6-11Z"/><path d="M15 19h29M20 11h21M23 27h27"/>',
    "grid": '<rect x="9" y="9" width="46" height="46" rx="2"/><path d="M24 9v46M40 9v46M9 24h46M9 40h46"/>',
    "map": '<path d="M9 16l15-7 16 7 15-7v39l-15 7-16-7-15 7Z"/><path d="M24 9v39M40 16v39"/>',
    "evidence": '<path d="M15 8h29l8 8v40H15Z"/><path d="M44 8v10h10M22 29h22M22 37h22M22 45h14"/>',
    "audit": '<circle cx="29" cy="29" r="18"/><path d="M42 42l14 14M20 29l6 6 12-13"/>',
    "agent": '<rect x="10" y="16" width="44" height="36" rx="8"/><circle cx="25" cy="33" r="3"/><circle cx="39" cy="33" r="3"/><path d="M24 43h16M32 9v7M28 9h8"/>',
    "tool": '<path d="M39 10a14 14 0 0 0-14 18L10 43l11 11 15-15a14 14 0 0 0 18-14l-9 8-10-4-4-10Z"/>',
    "action": '<path d="M12 51l4-17 26-26 14 14-26 26Z"/><path d="M16 34l14 14M38 12l14 14"/>',
    "priority": '<path d="M13 52h38M17 45h10V29H17ZM31 45h10V20H31ZM45 45h10V10H45Z"/>',
    "who_guidance": '<circle cx="32" cy="32" r="23"/><path d="M9 32h46M32 9v46M18 18c9 9 19 9 28 0M18 46c9-9 19-9 28 0"/>',
    "un_habitat_guidance": '<path d="M9 31l23-19 23 19v24H9Z"/><path d="M22 55V38h20v17M32 12v43"/>',
    "sdg": '<circle cx="32" cy="32" r="23"/><path d="M32 9v9M32 46v9M9 32h9M46 32h9M16 16l7 7M41 41l7 7M48 16l-7 7M23 41l-7 7"/>',
    "city": '<path d="M8 56h48M13 56V27h13v29M26 56V12h16v44M42 56V35h10v21"/><path d="M31 21h6M31 30h6M31 39h6"/>',
    "transferability": '<circle cx="19" cy="20" r="8"/><circle cx="45" cy="44" r="8"/><path d="M27 20h20l-6-6M37 44H17l6 6"/>',
    "boundary": '<path d="M32 7l24 43H8Z"/><path d="M32 22v14M32 45h.1"/>',
}


def make_icons() -> list[Path]:
    paths=[]
    for name, drawing in ICON_DRAWINGS.items():
        raw = f'''<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><title>{esc(name)}</title><g fill="none" stroke="{NAVY}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">{drawing}</g></svg>'''
        path = PACK / f"05_icons/{name}.svg"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(raw, encoding="utf-8")
        render_svg(path, out_width=256)
        paths.append(path)
    # Visual inventory board.
    body=rect(0,0,W,H,LIGHT)+header("ICON SYSTEM")+text(72,155,"HeatSafe 线性图标系统", "h2", NAVY, weight=700)
    for i, (name, drawing) in enumerate(ICON_DRAWINGS.items()):
        x=72+(i%8)*190; y=220+(i//8)*155
        body += rect(x,y,150,122,WHITE,LINE,7,1)+f'<g transform="translate({x+43},{y+16})" fill="none" stroke="{NAVY}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">{drawing}</g>'+text(x+75,y+105,name.replace('_',' '),"tiny",MUTED,anchor="middle")
    _write_named("05_icons","icon_system_contact_sheet",body)
    return paths


def node(x: float, y: float, w: float, h: float, title: str, subtitle: str, accent: str, *, dark: bool=False) -> str:
    fill = "#102A43" if dark else WHITE
    stroke = "#294A68" if dark else LINE
    tc = WHITE if dark else NAVY
    sc = "#C7D4E0" if dark else MUTED
    return rect(x,y,w,h,fill,stroke,7,2)+rect(x,y,8,h,accent,radius=7)+text(x+24,y+42,title,"small mono",tc,weight=700)+text(x+24,y+72,subtitle,"tiny",sc)


def make_pipeline() -> list[Path]:
    def body(dark=False):
        bg=NAVY if dark else LIGHT
        out=rect(0,0,W,H,bg)+(rect(0,0,W,H,"url(#grid)") if dark else "")+header("DATA TO ACTION",2,dark=dark)
        out+=text(72,155,"公开数据到可追溯行动", "h2", WHITE if dark else NAVY, weight=700)
        out+=text(74,202,"PUBLIC DATA → SPATIAL PROCESSING → RISK → AGENT → ACTION → EVIDENCE", "small mono", "#9FE0B7" if dark else GREEN, weight=700)
        top=[("WorldPop","population"),("Landsat 9","LST"),("Sentinel-2","NDVI · water"),("ERA5-Land","temporal heat")]
        for i,(a,b) in enumerate(top):
            x=75+i*280
            out+=node(x,280,240,90,a,b,WATER,dark=dark)
            out+=line(x+120,370,x+120,430,WATER,2,.7)
        out+=line(195,430,1180,430,WATER,2,.7)+line(1180,430,1180,325,WATER,2,.7)
        out+=arrow(1180,325,1210,WATER)
        out+=node(1220,280,300,90,"250 m GRID","aligned spatial unit",CORAL,dark=dark)
        stages=[("H / E / V / A","transparent diagnosis",CORAL),("RELATIVE RISK","priority within AOI",ORANGE),("GROUNDED AGENT","inspect · compare · explain",WATER),("ACTION PRIORITY","why + evidence + guidance",GREEN),("EVIDENCE","traceable boundary",GREEN)]
        for i,(a,b,c) in enumerate(stages):
            x=1275-i*300
            out+=node(x,520,250,112,a,b,c,dark=dark)
            if i<4: out+=left_arrow(x-5,576,x-25,CORAL)
        out+=varrow(1400,370,500,CORAL)
        out+=text(75,735,"主线：DATA → DIAGNOSIS → EXPLANATION → PRIORITY → ACTION → EVIDENCE", "body", WHITE if dark else NAVY, weight=700)
        out+=footer("EDITABLE SVG",dark=dark)
        return out
    a=_write_named("06_data_pipeline","data_to_action_pipeline",body(False))
    b=_write_named("06_data_pipeline","data_to_action_pipeline_dark",body(True))
    return [a,b]


def make_agent_architecture() -> Path:
    body=rect(0,0,W,H,LIGHT)+header("GROUNDED AGENT",3)+text(72,155,"Agent 的自由度被 Evidence 约束", "h2", NAVY, weight=700)
    body+=text(74,202,"LLM understands intent; tools own facts; deterministic controls own boundaries.","small",MUTED)
    top=[("USER QUESTION","natural language",WATER),("GLM AGENT","intent + planning",CORAL),("PUBLIC TOOLS","8 bounded capabilities",WATER),("DATA SERVICE","frozen facts",WATER)]
    for i,(a,b,c) in enumerate(top):
        x=58+i*382; y=280
        body+=node(x,y,330,116,a,b,c)
        if i<3: body+=arrow(x+335,y+58,x+373,CORAL)
    bottom=[("GROUNDED ANSWER","traceable response",GREEN),("VALIDATOR","fail closed",CORAL),("RENDERER","deterministic output",GREEN),("EVIDENCE LEDGER","metric · value · grid",GREEN)]
    for i,(a,b,c) in enumerate(bottom):
        x=58+i*382; y=495
        body+=node(x,y,330,116,a,b,c)
        if i>0:
            body+=left_arrow(x-9,y+58,x-47,CORAL)
    body+=varrow(1430,396,476,CORAL)
    body+=rect(58,715,700,94,PALE_GREEN,"none",7)+text(80,752,"SUPPORTED", "small mono", GREEN, weight=700)+text(80,784,"inspect · compare · query · explain · recommend actions", "small", NAVY)
    body+=rect(790,715,752,94,PALE_CORAL,"none",7)+text(812,752,"BOUNDARY", "small mono", CORAL, weight=700)+text(812,784,"no effect estimate · no mortality probability · no absolute city risk", "small", NAVY)
    return _write_named("07_agent_architecture","grounded_agent_architecture",body)


def make_action_intelligence() -> Path:
    body=rect(0,0,W,H,WHITE)+header("ACTION INTELLIGENCE",4)+text(72,155,"诊断决定优先级，guidance 支持行动类别", "h2", NAVY, weight=700)
    body+=text(74,202,"Contribution points determine PRIORITY, not intervention effectiveness.","small mono",CORAL,weight=700)
    contrib=[("Hazard","33.6",CORAL),("Exposure","25.0",ORANGE),("Vulnerability","20.0",GREEN),("Adaptive deficit","11.6",WATER)]
    for i,(a,v,c) in enumerate(contrib):
        y=292+i*88
        body+=text(76,y+25,a,"small",NAVY,weight=700)+rect(230,y,410*float(v)/36,38,c,radius=4)+text(655,y+27,f"{v} pts","small mono",c,anchor="end",weight=700)
    body+=arrow(710,430,790,CORAL)+text(750,408,"PRIORITY", "tiny mono",CORAL,anchor="middle",weight=700)
    actions=[("1","热暴露缓解","33.6 pts",CORAL),("2","人口暴露管理","25.0 pts",ORANGE),("3","脆弱人群保护","20.0 pts",GREEN)]
    for i,(rank,title_,pts,c) in enumerate(actions):
        y=275+i*130
        body+=rect(805,y,390,106,WHITE,LINE,7,2)+rect(805,y,9,106,c,radius=7)+circle(852,y+53,25,c)+text(852,y+61,rank,"small mono",WHITE,anchor="middle",weight=700)+text(895,y+45,title_,"body",NAVY,weight=700)+text(895,y+76,pts,"small mono",c,weight=700)
    body+=arrow(1210,430,1282,GREEN)+text(1245,408,"GUIDANCE", "tiny mono",GREEN,anchor="middle",weight=700)
    body+=rect(1300,300,230,250,PALE_GREEN,"none",7)+text(1415,360,"WHO", "h3",GREEN,anchor="middle",weight=700)+line(1338,390,1492,390,"#B7DFC8",2)+text(1415,440,"UN-Habitat", "h3",GREEN,anchor="middle",weight=700)+text(1415,505,"public guidance", "small",MUTED,anchor="middle")
    body+=rect(75,690,1450,98,NAVY,"none",7)+text(100,730,"TRACEABLE ACTION CARD", "small mono","#9FE0B7",weight=700)+text(100,766,"Priority  ·  Recommendation  ·  Why  ·  Evidence  ·  Guidance  ·  Limitation", "body",WHITE)
    body+=footer("EDITABLE SVG")
    return _write_named("08_action_intelligence","action_intelligence_traceable_priority",body)


def copy_sdg_assets() -> dict[int, Path]:
    out={}
    SDG_CACHE.mkdir(parents=True, exist_ok=True)
    for code, temporary in SDG_TMP.items():
        cached = SDG_CACHE / f"E_SDG_Icons-{code:02d}_official.jpg"
        if not cached.exists():
            if not temporary.exists():
                raise FileNotFoundError(f"Missing official SDG source asset: {cached}")
            shutil.copy2(temporary, cached)
        source = cached
        destination=PACK/f"09_sdg/E_SDG_Icons-{code:02d}_official.jpg"
        shutil.copy2(source,destination)
        out[code]=destination
    provenance={str(k):{"url":f"https://sdgs.un.org/sites/default/files/goals/E_SDG_Icons-{k:02d}.jpg","path":str(v.relative_to(ROOT)),"sha256":hashlib.sha256(v.read_bytes()).hexdigest()} for k,v in out.items()}
    (PACK/"09_sdg/source.json").write_text(json.dumps({"official_source":"United Nations SDG resources","assets":provenance},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (SDG_CACHE.parent/"source.txt").write_text(
        "Official source: https://sdgs.un.org/goals\n"
        "Direct asset pattern: https://sdgs.un.org/sites/default/files/goals/E_SDG_Icons-XX.jpg\n"
        "Assets retained without recoloring or redesign: SDG 3, 10, 11, 13.\n",
        encoding="utf-8",
    )
    return out


def make_sdg_map(sdgs: dict[int, Path]) -> Path:
    body=rect(0,0,W,H,LIGHT)+header("SDG IMPACT",5)+text(72,155,"HeatSafe 如何连接 SDG 3 / 10 / 11 / 13", "h2", NAVY, weight=700)
    body+=rect(70,250,320,410,NAVY,"none",8)+text(230,330,"HeatSafe", "h2",WHITE,anchor="middle",weight=700)+text(230,380,"2030", "h1",CORAL,anchor="middle",weight=700)+multiline(230,475,["Risk diagnosis","Grounded Agent","Action intelligence"],18,"#C7D4E0",36,400,"middle")
    body+=arrow(400,455,458,GREEN)+line(458,300,458,610,GREEN,3,.7)
    mappings=[(3,"健康与福祉","重点保护高温敏感人群"),(10,"减少不平等","识别暴露与脆弱差异"),(11,"可持续城市和社区","支持城市高温韧性治理"),(13,"气候行动","支持基于证据的适应决策")]
    for i,(code,zh,claim) in enumerate(mappings):
        x=500+(i%2)*520; y=245+(i//2)*255
        body+=f'<image href="{embedded(sdgs[code])}" x="{x}" y="{y}" width="170" height="170" preserveAspectRatio="xMidYMid meet"/>'
        body+=text(x+195,y+54,f"SDG {code}","small mono",NAVY,weight=700)+text(x+195,y+91,zh,"body",NAVY,weight=700)+multiline(x+195,y+130,[claim],16,MUTED,26,400)
        if i % 2 == 0:
            body+=line(458,y+85,x-18,y+85,GREEN,2,.7)
    body+=text(72,770,"官方 SDG 图标保持原始颜色与比例；HeatSafe 仅呈现项目贡献映射。", "small",MUTED)
    body+=footer("OFFICIAL SDG ASSETS")
    return _write_named("09_sdg","heatsafe_sdg_3_10_11_13_mapping",body)


def make_maps_and_charts(data: dict) -> list[Path]:
    grids=data["grids"]
    top=data["summary"]["top_10_hotspots"][0]
    body=rect(0,0,W,H,LIGHT)+header("RISK MAP",3)+text(72,150,"20 × 20 相对热风险矩阵", "h2", NAVY, weight=700)
    body+=mini_grid(grids,130,210,28,selected=top["grid_id"])
    body+=text(820,260,"杭州分析区域", "h2", NAVY, weight=700)+text(822,305,"5 km × 5 km  ·  250 m GRID", "small mono",MUTED)
    stats=data["summary"]
    for i,(a,v,c) in enumerate([("LAND",stats["analyzable_land_grid_count"],GREEN),("WATER",stats["water_excluded_grid_count"],WATER),("P90",f'{stats["risk_p90"]:.1f}',ORANGE),("MAX",f'{stats["risk_max"]:.1f}',CORAL)]):
        x=820+(i%2)*300; y=390+(i//2)*140
        body+=text(x,y,a,"small mono",MUTED,weight=700)+text(x,y+58,v,"h2 mono",c,weight=700)
    body+=rect(820,690,520,32,"url(#heat)",LINE,4,1)+text(820,750,"0", "small mono",MUTED)+text(1080,750,"50", "small mono",MUTED,anchor="middle")+text(1340,750,"100", "small mono",MUTED,anchor="end")
    body+=rect(1370,690,32,32,WATER)+text(1415,714,"water excluded","small",MUTED)
    body+=footer("REAL FROZEN GRID DATA")
    map_path=_write_named("10_maps","risk_heatmap_20x20_editable",body)

    land=sorted(float(g["risk_score"]) for g in grids if g["analysis_status"]=="ANALYZABLE_LAND")
    bins=[(0,20),(20,40),(40,60),(60,70),(70,80),(80,85),(85,90),(90,101)]
    counts=[sum(lo<=v<hi for v in land) for lo,hi in bins]
    labels=["0–20","20–40","40–60","60–70","70–80","80–85","85–90","90–100"]
    body=rect(0,0,W,H,WHITE)+header("RISK DISTRIBUTION",3)+text(72,155,"315 个陆地格网的 Risk Score Distribution", "h2", NAVY, weight=700)
    body+=text(74,202,"Editable vector chart generated from the frozen science JSON", "small mono",GREEN,weight=700)
    maxc=max(counts); chart_x=120; chart_y=285; chart_h=405; bw=115; gap=42
    body+=line(chart_x,chart_y+chart_h,1460,chart_y+chart_h,NAVY,2)
    for i,(label_,count) in enumerate(zip(labels,counts)):
        x=chart_x+i*(bw+gap); bh=chart_h*count/maxc
        c=heat_color((bins[i][0]+min(bins[i][1],100))/2)
        body+=rect(x,chart_y+chart_h-bh,bw,bh,c,radius=5)+text(x+bw/2,chart_y+chart_h-bh-15,count,"small mono",NAVY,anchor="middle",weight=700)+text(x+bw/2,chart_y+chart_h+34,label_,"tiny mono",MUTED,anchor="middle")
    body+=text(120,790,f'Median {stats["risk_median"]:.1f}',"body mono",NAVY,weight=700)+text(570,790,f'P90 {stats["risk_p90"]:.1f}',"body mono",ORANGE,weight=700)+text(970,790,f'Maximum {stats["risk_max"]:.1f}',"body mono",CORAL,weight=700)
    body+=footer("REAL DATA · EDITABLE SVG")
    dist=_write_named("11_charts","risk_distribution_315_land_grids",body)

    vals=[("Hazard",33.6,CORAL),("Exposure",25.0,ORANGE),("Vulnerability",20.0,GREEN),("Adaptive deficit",11.6,WATER)]
    body=rect(0,0,W,H,LIGHT)+header("RISK EXPLANATION",3)+text(72,155,"Top-1 H / E / V / A 加权贡献", "h2", NAVY, weight=700)+text(74,202,"M4B-R-5EEC8B7710-G-R16-C13  ·  Risk 90.2", "small mono",MUTED)
    for i,(name,value,c) in enumerate(vals):
        y=290+i*115
        body+=text(100,y+35,name,"body",NAVY,weight=700)+rect(360,y,840*value/36,56,c,radius=5)+text(1260,y+40,f"{value:.1f} pts","body mono",c,anchor="end",weight=700)
    body+=rect(100,765,1160,58,PALE_CORAL,"none",7)+text(680,803,"最大加权贡献项 ≠ 因果驱动", "body",CORAL,anchor="middle",weight=700)+footer("REAL TOP-1 VALUES")
    contribution=_write_named("11_charts","top1_heva_contribution_chart",body)
    return [map_path,dist,contribution]


def make_decorative() -> list[Path]:
    body=rect(0,0,W,H,"none")
    pts=[(140,450),(330,250),(520,520),(760,300),(950,570),(1220,260),(1450,460)]
    for i,(x,y) in enumerate(pts):
        if i<len(pts)-1: body+=line(x,y,pts[i+1][0],pts[i+1][1],WATER,3,.45)
        body+=circle(x,y,13,GREEN if i%3 else CORAL)
    p1=_write_named("12_decorative","evidence_node_network",body)
    body=rect(0,0,W,H,"none")+''.join(f'<path d="M{-100+i*120} 900C{100+i*95} 610 {190+i*90} 310 {280+i*92} 0" fill="none" stroke="{CORAL if i%2 else WATER}" stroke-width="2" opacity=".18"/>' for i in range(15))
    p2=_write_named("12_decorative","heat_contour_texture",body)
    body=rect(0,0,W,H,"none")+rect(0,0,280,16,CORAL)+rect(0,16,130,7,GREEN)+rect(1450,830,150,70,NAVY)+text(1525,874,"HS 2030","tiny mono",WHITE,anchor="middle",weight=700)
    p3=_write_named("12_decorative","competition_corner_motif",body)
    return [p1,p2,p3]


def make_templates(grids: list[dict]) -> list[Path]:
    names=[]
    # Each template is a practical slide skeleton rather than a decorative mockup.
    specs=[
        ("01_cover", [(70,150,720,560,"title"),(1030,185,470,470,"hero")]),
        ("02_toc", [(90,240,1420,420,"five-stage navigation")]),
        ("03_section", [(80,230,760,380,"section statement"),(1050,220,450,450,"data motif")]),
        ("04_two_column", [(75,220,690,520,"left content"),(835,220,690,520,"right visual")]),
        ("05_data_story", [(75,220,460,520,"claim"),(575,220,950,520,"evidence visual")]),
        ("06_big_chart", [(90,210,1420,560,"editable chart")]),
        ("07_product_screenshot", [(75,220,980,525,"cropped product UI"),(1090,220,435,525,"callouts")]),
        ("08_architecture", [(75,230,1450,480,"system flow")]),
        ("09_action_card", [(75,220,450,520,"diagnosis"),(575,220,950,520,"priority cards")]),
        ("10_conclusion", [(75,220,850,500,"impact statement"),(1030,260,450,400,"SDG / migration")]),
    ]
    for idx,(name,areas) in enumerate(specs):
        dark=name in ("01_cover","03_section","10_conclusion")
        body=rect(0,0,W,H,NAVY if dark else LIGHT)+header("LAYOUT TEMPLATE",None,dark=dark)+text(72,155,name.replace('_',' ').upper(),"h2",WHITE if dark else NAVY,weight=700)
        for j,(x,y,w,h,label) in enumerate(areas):
            fill="#102A43" if dark else WHITE; stroke="#294A68" if dark else LINE
            body+=rect(x,y,w,h,fill,stroke,8,2)+text(x+w/2,y+h/2,label,"body",CORAL if j else (WHITE if dark else NAVY),anchor="middle",weight=700)
        body+=footer("EDITABLE LAYOUT",dark=dark)
        path=_write_named("13_templates",f"template_{name}",body)
        names.append(path)
    spec_lines=["# HeatSafe Competition Template Layout Spec","","Canvas: 1600 × 900 (16:9)","Safe margin: 72 px","Title zone: y 120–205 px","Footer baseline: y 844 px","","## Templates"]
    for name,_ in specs: spec_lines += ["",f"- `{name}`: see matching editable SVG and PNG preview."]
    spec_lines += ["","## Typography","","- Display: Microsoft YaHei / Noto Sans CJK SC fallback","- Data labels: Aptos Mono / Consolas fallback","- Never use important body copy below an 18 pt PowerPoint equivalent.","","## Identity rule","","Organizer marks stay independent from the HeatSafe Project Mark. The project mark is not an official event or institutional logo."]
    (PACK/"13_templates/template_layout_spec.md").write_text("\n".join(spec_lines)+"\n",encoding="utf-8")
    return names


def make_contact_sheet(sections: list[tuple[str, list[Path]]]) -> Path:
    # A tall review board lets the user compare the six decisions that matter.
    thumb_w, thumb_h = 560, 315
    margin=70; gap=42; title_h=95; section_label_h=58
    rows=sum(math.ceil(len(paths)/3) for _,paths in sections)
    canvas_h=title_h+len(sections)*section_label_h+rows*(thumb_h+74)+margin
    im=Image.new("RGB",(1920,canvas_h),(245,247,249)); d=ImageDraw.Draw(im)
    font_path="/mnt/c/Windows/Fonts/msyh.ttc"
    bold_path="/mnt/c/Windows/Fonts/msyhbd.ttc"
    f_title=ImageFont.truetype(bold_path,38); f_section=ImageFont.truetype(bold_path,25); f_label=ImageFont.truetype(font_path,17); f_small=ImageFont.truetype(font_path,14)
    d.rectangle((0,0,1920,95),fill=(7,22,42)); d.text((70,24),"热韧智行 · HeatSafe 2030  Competition Visual Identity V1",font=f_title,fill=(255,255,255))
    y=115
    for section,paths in sections:
        d.text((70,y),section,font=f_section,fill=(7,22,42)); d.line((70,y+39,1850,y+39),fill=(215,224,234),width=2); y+=section_label_h
        for start in range(0,len(paths),3):
            row=paths[start:start+3]
            for j,path in enumerate(row):
                png=path.with_suffix(".png")
                with Image.open(png).convert("RGB") as src:
                    thumb=ImageOps.contain(src,(thumb_w,thumb_h),Image.Resampling.LANCZOS)
                x=70+j*(thumb_w+50)
                d.rounded_rectangle((x-4,y-4,x+thumb_w+4,y+thumb_h+4),radius=8,fill=(255,255,255),outline=(215,224,234),width=2)
                im.paste(thumb,(x+(thumb_w-thumb.width)//2,y+(thumb_h-thumb.height)//2))
                label=path.stem.replace("_"," ")
                d.text((x,y+thumb_h+17),label,font=f_label,fill=(21,37,56))
                d.text((x,y+thumb_h+44),"SVG + PNG · editable vector source",font=f_small,fill=(90,108,126))
            y+=thumb_h+74
    path=PACK/"HeatSafe2030_competition_identity_contact_sheet.png"
    im.save(path,optimize=True)
    shutil.copy2(path,PACK/"14_contact_sheet/HeatSafe2030_competition_identity_contact_sheet.png")
    return path


def write_readme(counts: dict[str,int], data: dict) -> None:
    summary=data["summary"]
    content=f"""# 热韧智行 Competition Visual Identity Pack V1

Team: **热韧智行**  
Product: **HeatSafe 2030**

This pack is a reusable visual system for competition presentations, videos,
posters and project documentation. It does not modify the science model or the
formal PowerPoint deck.

## Locked message

- 看见热风险，行动有依据。
- See the heat risk. Act on evidence.
- DATA → DIAGNOSIS → EXPLANATION → PRIORITY → ACTION → EVIDENCE

## Data fidelity

Generated from the frozen analysis artifact:

- Total grids: {summary['total_grid_count']}
- Analyzable land: {summary['analyzable_land_grid_count']}
- Excluded water: {summary['water_excluded_grid_count']}
- Median risk: {summary['risk_median']:.1f}
- P90: {summary['risk_p90']:.1f}
- Maximum: {summary['risk_max']:.1f}

Risk is relative within the current analysis area. Contribution points explain
priority, not intervention effectiveness or causality.

## Asset counts

```json
{json.dumps(counts,ensure_ascii=False,indent=2)}
```

## Branding status

- UNSD: official lockup extracted from an embedded image object in an official `unstats.un.org` PDF.
- UN Global Hub: official website asset.
- Zhejiang Lab: official website asset.
- 2026 event Logo: not found; do not invent one. Use editable event-name text.
- HeatSafe project marks: project-owned concepts, explicitly non-official.
- SDG 3/10/11/13: official UN SDG icon files, original colors retained.

Review the large contact sheet before selecting a cover, TOC or project mark.
No asset in this pack has been integrated into the formal PowerPoint yet.
"""
    (PACK/"README.md").write_text(content,encoding="utf-8")


def build() -> None:
    setup_fontconfig()
    for dirname in DIRS:
        (PACK/dirname).mkdir(parents=True,exist_ok=True)
    data=json.loads(DATA.read_text(encoding="utf-8"))
    grids=data["grids"]
    logos=copy_official_assets()
    brand=make_brand_marks(grids)
    covers=make_covers(grids,logos)
    tocs=make_tocs()
    sections=make_sections(grids)
    backgrounds=make_backgrounds(grids)
    icons=make_icons()
    pipelines=make_pipeline()
    agent=make_agent_architecture()
    action=make_action_intelligence()
    sdgs=copy_sdg_assets()
    sdg_map=make_sdg_map(sdgs)
    maps_charts=make_maps_and_charts(data)
    decorative=make_decorative()
    templates=make_templates(grids)
    contact=make_contact_sheet([
        ("01 · PROJECT MARK OPTIONS",brand),
        ("02 · COVER OPTIONS",covers),
        ("03 · TABLE OF CONTENTS",tocs),
        ("04 · SECTION DIVIDERS",sections),
        ("05 · BACKGROUND SYSTEM",backgrounds),
        ("06 · ICON SYSTEM",[PACK/"05_icons/icon_system_contact_sheet.svg"]),
        ("07 · DATA / AGENT / ACTION ARCHITECTURE",pipelines+[agent,action]),
        ("08 · SDG / REAL MAP / EDITABLE CHARTS",[sdg_map]+maps_charts),
        ("09 · REUSABLE TEMPLATES",templates),
    ])
    counts={dirname:sum(1 for p in (PACK/dirname).rglob("*") if p.is_file()) for dirname in DIRS}
    write_readme(counts,data)
    manifest={
        "status":"COMPETITION_IDENTITY_ASSETS_READY_FOR_REVIEW",
        "team":"热韧智行","project":"HeatSafe 2030",
        "source_data":str(DATA.relative_to(ROOT)),
        "source_data_sha256":hashlib.sha256(DATA.read_bytes()).hexdigest(),
        "counts":counts,
        "contact_sheet":str(contact.relative_to(ROOT)),
        "official_assets_used":["UNSD official PDF embedded image","UN Global Hub official web asset","Zhejiang Lab official web asset","UN SDG icons 3, 10, 11, 13"],
        "unsd_status":"OFFICIAL_UNSD_LOCKUP_EXTRACTED",
        "event_logo_status":"NOT_FOUND_DO_NOT_INVENT",
        "ppt_integration":"NOT_STARTED",
    }
    (PACK/"identity_manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(manifest,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    build()
