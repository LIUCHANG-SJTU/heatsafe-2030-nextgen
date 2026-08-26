# ERA5-Land Temporal Method

The M3B reference is the 2026-07-31 02:31:22 UTC Landsat acquisition. ERA5-Land
is hourly, so the nearest timestamp is selected with half-hour ties rounded to
the later hour. No temporal interpolation is performed.

The baseline is the complete 1991-2020 hourly point series. Target intensity is
the empirical percentile of the target temperature among all July samples at
the same UTC hour. Historical statistics use that same reference population.
Quantiles use NumPy's recorded `linear` method.

Persistence uses 24 independent July P90 thresholds, one for each UTC hour.
The window is `[t_ref - 71h, t_ref]`; all 72 timestamps are required.

```text
intensity = historical percentile
persistence = min(consecutive hot hours at reference / 24, 1)
temporal severity = 0.7 * intensity + 0.3 * persistence
```

This is `TEMPORAL_HEAT_CONTEXT_HEURISTIC`, not an ECMWF heat index. One returned
ERA5 grid point is a shared temporal context for all pilot_v1 cells.
