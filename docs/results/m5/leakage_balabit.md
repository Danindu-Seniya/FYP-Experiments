Dataset `balabit`, 3 seed(s), 20-movement probes, commit `501ef2d`. Filter-aware top-1, mean ± SD over seeds. Chance top-1 = 0.143.

| Filter | Attacker sees intent | Attacker sees intent+timing | Attacker sees all | Attacker sees path |
| --- | --- | --- | --- | --- |
| raw (no filter) | 0.421 ± 0.031 | 0.732 ± 0.052 | 0.877 ± 0.068 | 0.830 ± 0.096 |
| resynth (default: 50 ms quantum) | 0.444 ± 0.004 | 0.573 ± 0.034 | 0.573 ± 0.058 | 0.396 ± 0.054 |
| resynth, original durations | 0.466 ± 0.002 | 0.592 ± 0.031 | 0.599 ± 0.034 | 0.426 ± 0.061 |
| resynth, Fitts durations | 0.449 ± 0.029 | 0.566 ± 0.028 | 0.624 ± 0.022 | 0.451 ± 0.035 |
| resynth, 250 ms quantum | 0.438 ± 0.020 | 0.552 ± 0.033 | 0.577 ± 0.051 | 0.377 ± 0.044 |
| resynth, no per-movement variation | 0.444 ± 0.004 | 0.573 ± 0.034 | 0.580 ± 0.033 | 0.410 ± 0.044 |
