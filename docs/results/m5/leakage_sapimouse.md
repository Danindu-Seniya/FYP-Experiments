Dataset `sapimouse`, 3 seed(s), 20-movement probes, commit `501ef2d`. Filter-aware top-1, mean ± SD over seeds. Chance top-1 = 0.012.

| Filter | Attacker sees intent | Attacker sees intent+timing | Attacker sees all | Attacker sees path |
| --- | --- | --- | --- | --- |
| raw (no filter) | 0.039 ± 0.008 | 0.209 ± 0.008 | 0.561 ± 0.018 | 0.574 ± 0.016 |
| resynth (default: 50 ms quantum) | 0.040 ± 0.010 | 0.081 ± 0.013 | 0.082 ± 0.008 | 0.059 ± 0.017 |
| resynth, original durations | 0.033 ± 0.009 | 0.089 ± 0.009 | 0.084 ± 0.017 | 0.070 ± 0.006 |
| resynth, Fitts durations | 0.036 ± 0.009 | 0.076 ± 0.017 | 0.087 ± 0.026 | 0.061 ± 0.008 |
| resynth, 250 ms quantum | 0.033 ± 0.005 | 0.112 ± 0.012 | 0.080 ± 0.025 | 0.066 ± 0.005 |
| resynth, no per-movement variation | 0.040 ± 0.010 | 0.081 ± 0.013 | 0.081 ± 0.016 | 0.076 ± 0.010 |
