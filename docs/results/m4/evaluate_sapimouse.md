Dataset `sapimouse`, 83 people in the evaluation group, 3 seed(s), 20-movement probes, commit `72c1b3f`. Chance top-1 = 0.012. Mean ± SD over seeds.

| Filter | Naive top-1 | Aware top-1 | Aware top-1 (whole session) | Aware EER | Heatmap shift (px) | Clicks kept | Time-to-click error (ms) | Judged human | Aware detector AUC |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| raw (no filter) | 0.561 ± 0.018 | 0.561 ± 0.018 | 0.663 ± 0.020 | 0.141 ± 0.019 | 0.0 | 100% | 0 | 1.00 | 0.50 |
| rrweb throttle 50 ms | 0.009 ± 0.000 | 0.422 ± 0.028 | 0.566 ± 0.035 | 0.169 ± 0.004 | 4.4 | 100% | 7 | 0.99 | 1.00 |
| coarsen 50 ms / 8 px | 0.024 ± 0.013 | 0.418 ± 0.018 | 0.518 ± 0.043 | 0.186 ± 0.007 | 3.2 | 100% | 24 | 1.00 | 1.00 |
| resample 50 ms | 0.009 ± 0.000 | 0.350 ± 0.017 | 0.434 ± 0.010 | 0.197 ± 0.003 | 9.1 | 100% | 0 | 0.95 | 1.00 |
| noise 5 px / 5 ms | 0.062 ± 0.005 | 0.302 ± 0.016 | 0.365 ± 0.030 | 0.216 ± 0.008 | 1.2 | 100% | 5 | 1.00 | 1.00 |
| noise 20 px / 20 ms | 0.022 ± 0.004 | 0.251 ± 0.020 | 0.289 ± 0.026 | 0.237 ± 0.015 | 3.5 | 100% | 19 | 1.00 | 1.00 |
| resynth, quantised, default model | 0.021 ± 0.000 | 0.099 ± 0.020 | 0.141 ± 0.041 | 0.316 ± 0.007 | 16.6 | 100% | 12 | 1.00 | 1.00 |
| resynth, Fitts, default model | 0.021 ± 0.006 | 0.079 ± 0.011 | 0.088 ± 0.032 | 0.307 ± 0.017 | 17.0 | 100% | 156 | 1.00 | 1.00 |
| resynth, quantised, fitted model | 0.025 ± 0.000 | 0.082 ± 0.008 | 0.137 ± 0.020 | 0.321 ± 0.002 | 19.4 | 100% | 12 | 1.00 | 1.00 |
| resynth, Fitts, fitted model | 0.020 ± 0.004 | 0.087 ± 0.026 | 0.100 ± 0.020 | 0.311 ± 0.006 | 19.0 | 100% | 158 | 1.00 | 1.00 |
