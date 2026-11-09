"""Phase 2.4.1 P0-C — Pearson correlation with a verified implementation.

Phase 2.4's calibrate.py contained a transcription error in its local
`evaluate()`:

    denom = sqrt(sum(cs**2)) * sum(ce**2)      # WRONG: 2nd term not sqrt'ed

which deflates r by a factor of ~sqrt(sum(ce**2)) (≈31 on the 144-pair
window), turning a true r≈0.85 into the reported 0.027. The older
validate.py `metrics()` had the correct formula, so Phase 2.2/2.3/2.3.1
results are unaffected.

This module is the single corrected implementation used by every Phase
2.4.1+ computation:
  * denominator sqrt(sum(cs**2) * sum(ce**2))  (both terms inside the root)
  * pairwise-complete handling of NaN (metrics only on jointly valid pairs)
  * zero-variance input → None (undefined), never a silent 0
  * constant-offset invariance holds by construction (asserted in tests)
  * cross-checkable against scipy.stats.pearsonr / numpy.corrcoef
"""
from __future__ import annotations

import math
from typing import Optional, Sequence


def pearson_r(x: Sequence[float], y: Sequence[float]) -> Optional[float]:
    """Pairwise-complete Pearson r. Returns None when undefined.

    Undefined means: no complete pairs, or either (pairwise-complete)
    variable has zero variance — the correlation is mathematically
    undefined there and returning 0.0 would be a silent lie.
    """
    pairs = [
        (float(a), float(b))
        for a, b in zip(x, y)
        if a is not None and b is not None and math.isfinite(float(a)) and math.isfinite(float(b))
    ]
    n = len(pairs)
    if n == 0:
        return None
    mx = sum(a for a, _ in pairs) / n
    my = sum(b for _, b in pairs) / n
    cs = [a - mx for a, _ in pairs]
    ce = [b - my for _, b in pairs]
    sxx = sum(v * v for v in cs)
    syy = sum(v * v for v in ce)
    denom = math.sqrt(sxx * syy)
    if denom == 0.0:
        return None  # zero variance on at least one side
    return float(sum(a * b for a, b in zip(cs, ce)) / denom)


def pearson_r_series(a, b) -> Optional[float]:
    """Convenience wrapper for two pandas/numpy series (drops NaN jointly)."""
    import numpy as np  # local import: keeps the pure-python core dependency-free

    xa = np.asarray(a, dtype=float)
    xb = np.asarray(b, dtype=float)
    mask = np.isfinite(xa) & np.isfinite(xb)
    if not mask.any():
        return None
    return pearson_r(xa[mask].tolist(), xb[mask].tolist())


def crosscheck_against_libraries(x, y) -> dict:
    """Independent verification of pearson_r against scipy and numpy.

    Returns a report dict; disagreement beyond 1e-9 raises AssertionError
    so a silent formula drift can never pass unnoticed in the pipeline.
    """
    import numpy as np

    r_own = pearson_r_series(x, y)
    report: dict = {"own_r": r_own}
    xa = np.asarray(x, dtype=float)
    xb = np.asarray(y, dtype=float)
    mask = np.isfinite(xa) & np.isfinite(xb)
    xa, xb = xa[mask], xb[mask]
    if r_own is None:
        report["reason"] = "undefined (no pairs or zero variance)"
        return report
    r_np = float(np.corrcoef(xa, xb)[0, 1])
    report["numpy_corrcoef_r"] = r_np
    if abs(r_np - r_own) > 1e-9:
        raise AssertionError(f"pearson_r disagrees with numpy.corrcoef: {r_own} vs {r_np}")
    try:
        from scipy.stats import pearsonr as scipy_pearsonr

        r_sp = float(scipy_pearsonr(xa, xb).statistic)
        report["scipy_pearsonr_r"] = r_sp
        if abs(r_sp - r_own) > 1e-9:
            raise AssertionError(f"pearson_r disagrees with scipy.stats.pearsonr: {r_own} vs {r_sp}")
    except ImportError:
        report["scipy"] = "unavailable in this environment (numpy cross-check only)"
    return report
