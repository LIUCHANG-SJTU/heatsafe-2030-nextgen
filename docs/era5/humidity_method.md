# Relative Humidity Method

ERA5-Land temperature and dewpoint are converted from Kelvin to Celsius.
Relative humidity is calculated deterministically with the Magnus approximation:

```text
RH = 100 * exp(17.625 * Td / (243.04 + Td)
               - 17.625 * T / (243.04 + T))
```

Only floating-point tolerance near 0% and 100% is clamped. Values outside a
broad numerical tolerance fail as likely unit/schema errors. Relative humidity
is explanatory in M3B and has no hazard weight.
