#!/usr/bin/env python3
"""Phase 2.5 Task G — research figures generated ONLY from frozen
seasonal_v1 data and Phase 2.5 experiment outputs. Every figure carries
real units, years, station/grid, product, sample sizes and limitation
notes in its subtitle; no placeholder art.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "research"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

DATASET = REPO / "research" / "occupational_heat" / "data_derived" / "seasonal_v1"
RESULTS = REPO / "research" / "occupational_heat" / "results" / "phase25"
YEARS = (2023, 2024, 2025, 2026)
SUBTITLE = ("station GHCNh CHI0000ZSHC (XIAOSHAN airport, 30.228N/120.432E) × "
            "ERA5-Land reanalysis-era5-land-timeseries cell 30.2N/120.4E | "
            "Jun01–Aug31, UTC axis | dataset seasonal_v1 | RESEARCH_ONLY, "
            "not a city-wide product")


def _style(ax, title):
    ax.set_title(title, fontsize=10)
    ax.text(0.5, -0.16, SUBTITLE, transform=ax.transAxes, ha="center", fontsize=5.5, wrap=True)


def fig_coverage() -> None:
    fig, axes = plt.subplots(2, 2, figsize=(11, 6), sharey=True)
    for ax, year in zip(axes.ravel(), YEARS):
        frame = pd.read_csv(DATASET / f"pairs_{year}.csv")
        times = pd.to_datetime(frame["era5_valid_time_utc"], utc=True)
        daily = frame.assign(d=times.dt.date).groupby("d").size()
        all_days = pd.date_range(f"{year}-06-01", f"{year}-08-31", freq="D", tz="UTC").date
        heights = [daily.get(d, 0) for d in all_days]
        ax.bar(range(len(heights)), heights, width=1.0, color="#c0392b" if year == 2026 else "#2c5f8a")
        for edge, label in ((0, "Jun"), (30, "Jul"), (61, "Aug")):
            ax.axvline(edge - 0.5, color="grey", lw=0.5)
            ax.text(edge, ax.get_ylim()[1] * 0.95, label, fontsize=7)
        ax.axhline(24, color="grey", ls=":", lw=0.6)
        _style(ax, f"{year}: matched hours per UTC day (n={len(frame)})")
    fig.tight_layout()
    fig.savefig(RESULTS / "fig1_coverage_matrix.png", dpi=150)
    plt.close(fig)


def fig_timeseries() -> None:
    fig, axes = plt.subplots(4, 1, figsize=(12, 10), sharex=False)
    for ax, year in zip(axes, YEARS):
        frame = pd.read_csv(DATASET / f"pairs_{year}.csv", parse_dates=["era5_valid_time_utc"])
        ax.plot(frame["era5_valid_time_utc"], frame["station_temperature_c"], lw=0.7, label="GHCNh station")
        ax.plot(frame["era5_valid_time_utc"], frame["era5_temperature_c"], lw=0.7, alpha=0.8, label="ERA5-Land raw")
        ax.set_ylabel("°C", fontsize=8)
        _style(ax, f"{year} summer (n={len(frame)} hours)")
        if year == YEARS[0]:
            ax.legend(fontsize=7, loc="upper left")
    fig.tight_layout()
    fig.savefig(RESULTS / "fig2_timeseries_4years.png", dpi=150)
    plt.close(fig)


def fig_residual_monthly() -> None:
    fig, ax = plt.subplots(figsize=(8, 4.5))
    width = 0.2
    for i, year in enumerate(YEARS):
        frame = pd.read_csv(DATASET / f"pairs_{year}.csv")
        times = pd.to_datetime(frame["era5_valid_time_utc"], utc=True)
        frame = frame.assign(month=times.dt.month)
        means = frame.groupby("month")["residual_c"].mean()
        ax.bar(np.arange(6, 9) + i * width, means.reindex([6, 7, 8]).values,
               width=width, label=str(year))
    ax.set_xticks(np.arange(6, 9) + 0.3)
    ax.set_xticklabels(["Jun", "Jul", "Aug"])
    ax.set_ylabel("residual (station − ERA5), °C")
    ax.axhline(0, color="black", lw=0.6)
    ax.legend(fontsize=7)
    _style(ax, "Monthly mean residual by year (positive = ERA5 cold-biased)")
    fig.tight_layout()
    fig.savefig(RESULTS / "fig3_residual_monthly.png", dpi=150)
    plt.close(fig)


def fig_model_comparison() -> None:
    path = RESULTS / "cross_year_evaluation.json"
    if not path.exists():
        return
    ev = json.loads(path.read_text(encoding="utf-8"))
    chosen = ev["chosen_model"]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    labels, a_mae, b_mae = [], [], []
    for year, sub in ev["years"].items():
        labels.append(f"{year} full")
        a_mae.append(sub["full_summer"]["A"]["mae_c"])
        b_mae.append(sub["full_summer"][chosen]["mae_c"])
        labels.append(f"{year} non-exposed")
        a_mae.append(sub["non_exposed_summer"]["A"]["mae_c"])
        b_mae.append(sub["non_exposed_summer"][chosen]["mae_c"])
    x = np.arange(len(labels))
    ax.bar(x - 0.18, a_mae, 0.36, label="A raw ERA5", color="#8aa9c6")
    ax.bar(x + 0.18, b_mae, 0.36, label=f"{chosen} calibration", color="#c0392b")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=7, rotation=20)
    ax.set_ylabel("MAE, °C")
    ax.legend(fontsize=7)
    _style(ax, f"Cross-year test MAE (model selected on 2024 only; chosen={chosen})")
    fig.tight_layout()
    fig.savefig(RESULTS / "fig4_model_comparison.png", dpi=150)
    plt.close(fig)


def fig_training_length() -> None:
    path = RESULTS / "training_length_ablation.csv"
    if not path.exists():
        return
    frame = pd.read_csv(path)
    frame = frame[frame["test"] == "2025_non_exposed_summer"]
    lengths = frame["train_length_days"].unique()
    order = {"6": 0, "14": 1, "30": 2, "60": 3, "full": 4}
    xs = sorted(lengths, key=lambda v: order[str(v)])
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for model, color in (("A", "#8aa9c6"), ("B", "#c0392b"), ("C", "#e67e22")):
        sub = frame[frame["model"] == model].set_index("train_length_days").reindex(xs)
        ax.plot(range(len(xs)), sub["mae_c"], marker="o", label=model, color=color)
    ax.set_xticks(range(len(xs)))
    ax.set_xticklabels([str(v) for v in xs])
    ax.set_xlabel("training length (days, from 2023 Jun 01)")
    ax.set_ylabel("MAE, °C")
    ax.legend(fontsize=7)
    _style(ax, "Training-length ablation, same locked test set (2025 non-exposed summer)")
    fig.tight_layout()
    fig.savefig(RESULTS / "fig5_training_length.png", dpi=150)
    plt.close(fig)


def fig_threshold_confusion() -> None:
    path = RESULTS / "cross_year_evaluation.json"
    if not path.exists():
        return
    ev = json.loads(path.read_text(encoding="utf-8"))
    chosen = ev["chosen_model"]
    fig, axes = plt.subplots(1, 2, figsize=(9, 4))
    for ax, year in zip(axes, (2025, 2026)):
        sub = ev["years"][str(year)]["full_summer"]
        for model, off in (("A", 0), (chosen, 0.45)):
            for th, h in (("th32", -0.25), ("th35", 0.15)):
                m = sub[model][th]
                fn = m["fn"]; tp = m["tp"]
                ax.barh(off + h, fn, height=0.18, color="#c0392b",
                        label=f"FN {model}/{th}" if year == 2025 else None)
                ax.barh(off + h, -tp, height=0.18, color="#2c5f8a")
        ax.set_yticks([0, 0.45])
        ax.set_yticklabels(["A raw", chosen], fontsize=8)
        ax.axvline(0, color="black", lw=0.7)
        ax.set_xlabel("hours (left: TP, right: FN)")
        _style(ax, f"{year}: missed ≥32/35 °C hours (red) vs detected (blue)")
    fig.tight_layout()
    fig.savefig(RESULTS / "fig6_threshold_confusion.png", dpi=150)
    plt.close(fig)


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    for maker in (fig_coverage, fig_timeseries, fig_residual_monthly,
                  fig_model_comparison, fig_training_length, fig_threshold_confusion):
        maker()
        print("done:", maker.__name__)


if __name__ == "__main__":
    main()
