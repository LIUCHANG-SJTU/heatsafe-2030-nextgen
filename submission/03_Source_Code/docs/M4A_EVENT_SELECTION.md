# M4A Heat Event Selection

M4A selects a Landsat acquisition, not a demo AOI and not a risk result. The
fixed search window is 2026-06-01 through 2026-08-20 over `pilot_v1`.

Candidates are Landsat 8/9 Collection 2 Level-2 scenes with Surface
Temperature and QA_PIXEL assets. QA excludes fill, dilated cloud, cirrus,
cloud, cloud shadow, and snow. A candidate enters temporal ranking only when
its pilot QA-valid fraction is at least 0.80 and its ERA5 72-hour window is
complete.

For each acquisition, the nearest ERA5 hour is compared with the 1991-2020
baseline from the same calendar month and UTC hour. Persistence compares each
of the preceding 72 timestamps with that timestamp's own month/hour P90, so a
window crossing a month boundary does not reuse the reference month's
thresholds.

```text
I = empirical same-month/same-hour temperature percentile
P = min(consecutive hot hours at reference / 24, 1)
S = 0.7 * I + 0.3 * P
```

Eligible events are ordered by maximum `S`, then higher pilot valid fraction,
lower scene cloud cover, smaller absolute ERA5 time offset, and stable
timestamp/scene ID order. Population, vulnerability, vegetation, adaptive
capacity, and risk scores are excluded from event selection. This screening
uses `pilot_v1` only as a QA proxy; M4B must revalidate QA for the eventual
demo AOI.
