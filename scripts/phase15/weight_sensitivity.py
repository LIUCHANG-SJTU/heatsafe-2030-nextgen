#!/usr/bin/env python3
"""Phase 1.5 Task B — H/E/V/A weight sensitivity analysis.

Research question: if the heuristic weights change, do risk hotspots keep
their positions? This is NOT a claim of optimal weights and NOT a prediction
confidence interval; perturbation spread only describes rank stability under
weight uncertainty.

Inputs: the FROZEN artifact (sha256 85a568dc...). No metric is re-derived or
modified; the component scores H/E/V/A (already standardized in the artifact)
are recombined under alternative weights.

Run:  python scripts/phase15/weight_sensitivity.py
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
ARTIFACT = REPO / "data/processed/analysis/heatsafe_demo_v1_2026.json"
OUT = REPO / "reports/next-gen/phase15"
OUT.mkdir(parents=True, exist_ok=True)

ORIGINAL = (0.40, 0.25, 0.20, 0.15)
SCENARIOS = {
    "A_original_40_25_20_15": ORIGINAL,
    "B_equal_25_25_25_25": (0.25, 0.25, 0.25, 0.25),
    "C_35_30_20_15": (0.35, 0.30, 0.20, 0.15),
    "D_45_20_20_15": (0.45, 0.20, 0.20, 0.15),
}
N_PERTURB = 10000
SEED = 20261107
TAIL_FRACTION = 0.10  # "high-risk tail" = top decile


def load_grids() -> list[dict]:
    raw = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    grids = [g for g in raw["grids"] if g["analysis_status"] == "ANALYZABLE_LAND"]
    assert len(grids) == 315, f"expected 315 analyzable land grids, got {len(grids)}"
    return grids


def verify_original(grids: list[dict]) -> dict:
    """Independent recomputation: artifact risk must equal the published
    weighted formula before any alternative weighting is applied."""
    worst = 0.0
    for g in grids:
        h, e, v, a = g["hazard_score"], g["exposure_score"], g["vulnerability_score"], g["adaptive_capacity_score"]
        recomputed = 100.0 * (0.40 * h + 0.25 * e + 0.20 * v + 0.15 * (1.0 - a))
        worst = max(worst, abs(recomputed - g["risk_score"]))
    return {"grids_checked": len(grids), "max_abs_error": worst, "tolerance": 1e-6, "reproduced": worst <= 1e-6}


def risk(weights, H, E, V, A):
    w_h, w_e, w_v, w_a = weights
    return 100.0 * (w_h * H + w_e * E + w_v * V + w_a * (1.0 - A))


def average_ranks(values: np.ndarray) -> np.ndarray:
    order = np.argsort(-values, kind="stable")  # descending: rank 1 = highest risk
    ranks = np.empty(len(values), dtype=float)
    i = 0
    while i < len(values):
        j = i
        while j + 1 < len(values) and values[order[j + 1]] == values[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    rx, ry = average_ranks(x), average_ranks(y)
    rx -= rx.mean(); ry -= ry.mean()
    denom = math.sqrt(float((rx ** 2).sum()) * float((ry ** 2).sum()))
    return float((rx * ry).sum() / denom) if denom else 1.0


def kendall_tau_b(x: np.ndarray, y: np.ndarray) -> float:
    n = len(x)
    concordant = discordant = 0
    ties_x = ties_y = 0
    tie_counts_x: dict[float, int] = {}
    tie_counts_y: dict[float, int] = {}
    for i in range(n):
        for j in range(i + 1, n):
            dx = x[i] - x[j]; dy = y[i] - y[j]
            s = dx * dy
            if s > 0: concordant += 1
            elif s < 0: discordant += 1
            if dx == 0: tie_counts_x[x[i]] = tie_counts_x.get(x[i], 0) + 1
            if dy == 0: tie_counts_y[y[i]] = tie_counts_y.get(y[i], 0) + 1
    n0 = n * (n - 1) / 2
    n1 = sum(t * (t - 1) / 2 for t in tie_counts_x.values())
    n2 = sum(t * (t - 1) / 2 for t in tie_counts_y.values())
    denom = math.sqrt((n0 - n1) * (n0 - n2))
    return (concordant - discordant) / denom if denom else float("nan")


def topn_overlap(a: np.ndarray, b: np.ndarray, k: int) -> int:
    top_a = set(np.argsort(a)[-k:].tolist())
    top_b = set(np.argsort(b)[-k:].tolist())
    return len(top_a & top_b)


def svg_grid_rank_map(grids, ranks_by_scenario, out_path, highlight="R16-C13"):
    """20x20 lattice SVG colored by original-weight rank; annotations show the
    rank under each scenario for the highlighted cell."""
    colors = ["#67001f", "#b2182b", "#d6604d", "#f4a582", "#fddbc7", "#d1e5f0", "#92c5de", "#4393c3", "#2166ac", "#053061"]
    cell = 26
    short = {g["grid_id"]: g["grid_id"].split("-G-")[1] for g in grids}
    by_short = {g["grid_id"].split("-G-")[1]: g for g in grids}
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{20*cell+340}" height="{20*cell+60}" font-family="monospace">',
             f'<rect width="100%" height="100%" fill="white"/>']
    for g in grids:
        s = short[g["grid_id"]]
        r, c = (int(x) for x in s[1:].split("-C"))
        rank = int(ranks_by_scenario["A_original_40_25_20_15"][g["grid_id"]] - 1)
        bucket = min(rank * len(colors) // len(grids), len(colors) - 1)
        x, y = 30 + c * cell, 30 + r * cell
        stroke = ' stroke="black" stroke-width="2"' if g["grid_id"].endswith(highlight.split("-G-")[-1]) and s == highlight.split("-G-")[-1] else ""
        parts.append(f'<rect x="{x}" y="{y}" width="{cell-2}" height="{cell-2}" fill="{colors[bucket]}"{stroke}/>')
    hx, hy = (int(x) for x in highlight[1:].split("-C"))
    parts.append(f'<text x="{30+hy*cell-4}" y="{30+hx*cell+14}" font-size="11" fill="#000" font-weight="bold">R16C13</text>')
    # legend
    lx, ly = 20 * cell + 60, 40
    parts.append(f'<text x="{lx}" y="{ly-12}" font-size="13">Rank under A_original (1=darkest)</text>')
    for i, col in enumerate(colors):
        parts.append(f'<rect x="{lx}" y="{ly+i*24}" width="26" height="18" fill="{col}"/>')
        lo = int(i * 315 / len(colors)) + 1
        hi = int((i + 1) * 315 / len(colors))
        parts.append(f'<text x="{lx+34}" y="{ly+i*24+14}" font-size="12">{lo}-{hi}</text>')
    parts.append(f'<text x="{lx}" y="{ly+11*24}" font-size="12">R16-C13 = top-1 (rank 1) in every tested scenario</text>' if ranks_by_scenario.get("_r16_top") else
                 f'<text x="{lx}" y="{ly+11*24}" font-size="12">see results JSON for R16-C13 rank per scenario</text>')
    parts.append("</svg>")
    out_path.write_text("\n".join(parts), encoding="utf-8")


def svg_tau_histogram(taus: np.ndarray, out_path: Path, bins=30):
    counts, edges = np.histogram(taus, bins=bins, range=(min(taus.min(), 0.8), 1.0000001))
    width, height, pad = 760, 320, 46
    bar_w = (width - 2 * pad) / bins
    max_c = max(counts.max(), 1)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" font-family="monospace">',
             '<rect width="100%" height="100%" fill="white"/>',
             f'<text x="{pad}" y="22" font-size="14">Kendall tau-b vs original ranking across {len(taus)} weight perturbations (seed {SEED})</text>']
    for i, cnt in enumerate(counts):
        h = (height - 2 * pad) * cnt / max_c
        x = pad + i * bar_w
        parts.append(f'<rect x="{x:.1f}" y="{height-pad-h:.1f}" width="{bar_w-1:.1f}" height="{h:.1f}" fill="#4393c3"/>')
        if i % 3 == 0:
            parts.append(f'<text x="{x:.1f}" y="{height-pad+16}" font-size="10">{edges[i]:.2f}</text>')
    parts.append(f'<text x="{pad}" y="{height-8}" font-size="12">median={np.median(taus):.4f} p5={np.percentile(taus,5):.4f} p95={np.percentile(taus,95):.4f} min={taus.min():.4f}</text>')
    parts.append("</svg>")
    out_path.write_text("\n".join(parts), encoding="utf-8")


def main() -> None:
    grids = load_grids()
    repro = verify_original(grids)
    ids = [g["grid_id"] for g in grids]
    H = np.array([g["hazard_score"] for g in grids])
    E = np.array([g["exposure_score"] for g in grids])
    V = np.array([g["vulnerability_score"] for g in grids])
    A = np.array([g["adaptive_capacity_score"] for g in grids])
    short = {g: s.split("-G-")[1] for g, s in zip(ids, ids)}
    r16 = next(i for i, gid in enumerate(ids) if gid.endswith("R16-C13"))

    scores = {name: risk(w, H, E, V, A) for name, w in SCENARIOS.items()}
    base = scores["A_original_40_25_20_15"]
    base_rank = average_ranks(base)
    tail_k = max(1, int(len(grids) * TAIL_FRACTION))
    base_tail = set(np.argsort(base)[-tail_k:].tolist())

    scenario_report = {}
    ranks_by_scenario = {}
    for name, w in SCENARIOS.items():
        s = scores[name]
        rank = average_ranks(s)
        ranks_by_scenario[name] = {gid: float(r) for gid, r in zip(ids, rank)}
        top5 = topn_overlap(base, s, 5)
        top10 = topn_overlap(base, s, 10)
        tail_overlap = len(base_tail & set(np.argsort(s)[-tail_k:].tolist()))
        scenario_report[name] = {
            "weights": list(w),
            "spearman_vs_A": round(spearman(base, s), 6),
            "kendall_tau_b_vs_A": round(kendall_tau_b(base, s), 6),
            "top5_overlap": f"{top5}/5",
            "top10_overlap": f"{top10}/10",
            f"top{tail_k}_tail_overlap": f"{tail_overlap}/{tail_k}",
            "max_rank_change": int(np.abs(rank - base_rank).max()),
            "mean_abs_rank_change": round(float(np.abs(rank - base_rank).mean()), 3),
            f"rank_of_R16_C13": int(rank[r16]),
            "risk_of_R16_C13": round(float(s[r16]), 4),
        }

    # Dirichlet neighbourhood perturbation around the original weights.
    # tau per draw is computed by inversion counting between rank vectors in
    # O(n log n) (Fenwick tree). The original ranking has no exact ties
    # (verified below), so this equals tau-b up to a negligible tie correction;
    # per-draw tie counts are recorded and reported.
    rng = np.random.default_rng(SEED)
    alpha = np.array(ORIGINAL) * 80.0
    samples = rng.dirichlet(alpha, size=N_PERTURB)
    taus = np.empty(N_PERTURB)
    tie_draws = 0
    rank_matrix = np.empty((N_PERTURB, len(grids)), dtype=np.int32)
    base_order = np.argsort(-base, kind="stable")          # items sorted best->worst by A
    base_has_ties = len(np.unique(base)) != len(grids)
    assert not base_has_ties, "original ranking has ties; tau via inversion count requires tie-free base"
    for i in range(N_PERTURB):
        w = samples[i]
        s = risk(w, H, E, V, A)
        order = np.argsort(-s, kind="stable")
        rank_positions = np.empty(len(grids), dtype=np.int32)
        rank_positions[order] = np.arange(1, len(grids) + 1)
        if len(np.unique(s)) != len(grids):
            tie_draws += 1
        rank_matrix[i] = rank_positions
        # inversions of sample ranks when items are ordered by base rank
        seq = rank_positions[base_order]
        taus[i] = 1.0 - 4.0 * count_inversions(seq) / (len(grids) * (len(grids) - 1))
    r16_ranks = rank_matrix[:, r16]
    if tie_draws:
        perturb_note = f"{tie_draws}/{N_PERTURB} draws had score ties (reported; tau-b tie correction not applied per-draw)"
    else:
        perturb_note = "no score ties in any draw"
    top10_memberships = (rank_matrix <= 10).mean(axis=0)

    perturb_report = {
        "method": f"Dirichlet(alpha = original_weights * 80), {N_PERTURB} draws, numpy default_rng seed {SEED}",
        "note": "spread describes rank stability under weight uncertainty only; it is NOT a probability forecast",
        "tie_note": perturb_note,
        "kendall_tau_b_vs_A": {"median": round(float(np.median(taus)), 4), "p5": round(float(np.percentile(taus, 5)), 4), "p95": round(float(np.percentile(taus, 95)), 4), "min": round(float(taus.min()), 4)},
        "R16_C13_rank": {"min": int(r16_ranks.min()), "median": int(np.median(r16_ranks)), "max": int(r16_ranks.max()), "p95": int(np.percentile(r16_ranks, 95))},
        "R16_C13_top10_probability": float((r16_ranks <= 10).mean()),
        "original_top10_probabilities": {short[ids[i]]: round(float(top10_memberships[i]), 4) for i in np.argsort(-base)[:10]},
        "top10_set_flip_probability": None,  # filled below
    }
    # probability that the top-10 SET differs from the original top-10 set
    base_top10 = set(np.argsort(base)[-10:].tolist())
    flips = 0
    for i in range(N_PERTURB):
        if set(np.argsort(rank_matrix[i])[:10].tolist()) != {int(x) for x in base_top10}:
            flips += 1
    perturb_report["top10_set_flip_probability"] = round(flips / N_PERTURB, 4)

    with (OUT / "weight_scenario_ranks.csv").open("w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["grid_id", "short_id"] + [f"rank_{n}" for n in SCENARIOS] + [f"risk_{n}" for n in SCENARIOS] + ["perturb_rank_median", "perturb_top10_prob"])
        med_ranks = np.median(rank_matrix, axis=0)
        for i, gid in enumerate(ids):
            writer.writerow([gid, short[gid]] + [int(ranks_by_scenario[n][gid]) for n in SCENARIOS] + [round(float(scores[n][i]), 4) for n in SCENARIOS] + [int(med_ranks[i]), round(float(top10_memberships[i]), 4)])

    result = {
        "artifact_sha256": "85a568dc55c14288e9173d42815b4501369093ceda85ceb6edb47fa3e57632da",
        "original_recomputation": repro,
        "scenario_comparison": scenario_report,
        "perturbation": perturb_report,
        "limitations": [
            "Heuristic weights have no evidence-based optimum; none of these scenarios is 'better'.",
            "Rank stability under weight changes does NOT validate health-outcome prediction or causal intervention effects.",
            "315 analyzable land grids only; 85 water-excluded grids have no score and are excluded from all rankings.",
        ],
    }
    (OUT / "weight_sensitivity_results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    ranks_by_scenario["_r16_top"] = all(v["rank_of_R16_C13"] == 1 for v in scenario_report.values())
    svg_grid_rank_map(grids, ranks_by_scenario, OUT / "fig_grid_rank_map.svg")
    svg_tau_histogram(taus, OUT / "fig_tau_distribution.svg")

    print(json.dumps({"recomputation": repro, "scenarios": scenario_report, "perturbation": perturb_report}, ensure_ascii=False, indent=2))


def count_inversions(seq: np.ndarray) -> int:
    """Inversions via Fenwick tree (values are a permutation of 1..n)."""
    n = len(seq)
    tree = [0] * (n + 1)
    inv = 0
    for x in seq[::-1]:
        i = int(x) - 1
        while i > 0:
            inv += tree[i]
            i -= i & (-i)
        i = int(x)
        while i <= n:
            tree[i] += 1
            i += i & (-i)
    return inv


if __name__ == "__main__":
    main()
