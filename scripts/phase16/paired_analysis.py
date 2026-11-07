#!/usr/bin/env python3
"""Phase 1.6 Task D — paired statistical comparison on the frozen 150-case
regression set (baseline vs next-gen, same questions, same artifact).

McNemar exact test (binomial on discordant pairs) + paired bootstrap of the
accuracy difference. Seed fixed; results deterministic.
"""
from __future__ import annotations

import itertools
import json
import math
from pathlib import Path

import numpy as np

BASE = Path("/home/liuchang/Projects/heatsafe-2030-nextgen/reports/next-gen/phase16/holdout150_baseline_rerun.json")
NEXT = Path("/home/liuchang/Projects/heatsafe-2030-nextgen/reports/next-gen/phase16/holdout150_phase16.json")
OUT = Path("/home/liuchang/Projects/heatsafe-2030-nextgen/reports/next-gen/phase16/paired_analysis.json")
SEED = 20261107
N_BOOT = 10000


def passes(path: Path) -> dict[str, bool]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return {r["id"]: bool(r["pass"]) for r in data["results"]}


def binom_p_value(k: int, n: int) -> float:
    """Exact two-sided binomial test, H0: p=0.5."""
    p = 0.0
    for i in range(min(k, n - k) + 1):
        logp = math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * math.log(0.5) + (n - i) * math.log(0.5)
        p += math.exp(logp)
    return min(1.0, p * 2)


def main() -> None:
    a = passes(BASE)   # competition baseline
    b = passes(NEXT)   # next-gen phase 1.6
    ids = sorted(set(a) & set(b))
    both_pass = sum(1 for i in ids if a[i] and b[i])
    only_base = [i for i in ids if a[i] and not b[i]]
    only_next = [i for i in ids if not a[i] and b[i]]
    both_fail = sum(1 for i in ids if not a[i] and not b[i])
    n01, n10 = len(only_base), len(only_next)
    acc_a = sum(1 for i in ids if a[i]) / len(ids)
    acc_b = sum(1 for i in ids if b[i]) / len(ids)

    p_value = binom_p_value(min(n01, n10), n01 + n10) if n01 + n10 else 1.0

    rng = np.random.default_rng(SEED)
    diffs = np.array([1.0 if b[i] else 0.0 for i in ids]) - np.array([1.0 if a[i] else 0.0 for i in ids])
    boots = np.empty(N_BOOT)
    n = len(ids)
    for i in range(N_BOOT):
        idx = rng.integers(0, n, n)
        boots[i] = diffs[idx].mean()
    lo, hi = np.percentile(boots, [2.5, 97.5])

    result = {
        "method": "McNemar exact (binomial two-sided) + paired bootstrap (10,000 resamples, seed 20261107)",
        "n_pairs": n,
        "baseline_accuracy": round(acc_a, 4),
        "nextgen_accuracy": round(acc_b, 4),
        "difference": round(acc_b - acc_a, 4),
        "discordant_baseline_only_wins": n01,
        "discordant_nextgen_only_wins": n10,
        "both_pass": both_pass,
        "both_fail": both_fail,
        "mcnemar_exact_p_value": round(p_value, 10),
        "bootstrap_diff_ci95": [round(float(lo), 4), round(float(hi), 4)],
        "baseline_only_won_ids": only_base,
        "nextgen_only_won_ids_count": n10,
        "note": "the 150-case set is now an EXPOSED REGRESSION SET for next-gen (used to locate Phase 1.5/1.6 defects); the paired comparison quantifies the improvement on these questions, not open-set generalization",
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
