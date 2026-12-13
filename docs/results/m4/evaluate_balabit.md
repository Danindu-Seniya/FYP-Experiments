Dataset `balabit`, 7 people in the evaluation group, 3 seed(s), 20-movement probes, commit `72c1b3f`. Chance top-1 = 0.143. Mean ± SD over seeds.

| Filter | Naive top-1 | Aware top-1 | Aware top-1 (whole session) | Aware EER | Heatmap shift (px) | Clicks kept | Time-to-click error (ms) | Judged human | Aware detector AUC |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| raw (no filter) | 0.877 ± 0.068 | 0.877 ± 0.068 | 0.952 ± 0.067 | 0.076 ± 0.027 | 0.0 | 100% | 0 | 1.00 | 0.50 |
| rrweb throttle 50 ms | 0.561 ± 0.045 | 0.881 ± 0.038 | 1.000 ± 0.000 | 0.076 ± 0.016 | 2.6 | 100% | 10 | 1.00 | 0.74 |
| coarsen 50 ms / 8 px | 0.765 ± 0.053 | 0.818 ± 0.072 | 0.857 ± 0.117 | 0.091 ± 0.027 | 3.1 | 100% | 83 | 0.98 | 0.97 |
| resample 50 ms | 0.127 ± 0.055 | 0.821 ± 0.064 | 1.000 ± 0.000 | 0.105 ± 0.020 | 4.9 | 100% | 0 | 0.99 | 1.00 |
| noise 5 px / 5 ms | 0.629 ± 0.043 | 0.822 ± 0.076 | 0.952 ± 0.067 | 0.103 ± 0.029 | 0.4 | 100% | 15 | 1.00 | 0.96 |
| noise 20 px / 20 ms | 0.469 ± 0.056 | 0.743 ± 0.088 | 0.857 ± 0.117 | 0.121 ± 0.028 | 1.8 | 100% | 57 | 1.00 | 0.99 |
| resynth, quantised, default model | 0.105 ± 0.039 | 0.622 ± 0.035 | 1.000 ± 0.000 | 0.205 ± 0.014 | 10.3 | 100% | 23 | 1.00 | 1.00 |
| resynth, Fitts, default model | 0.103 ± 0.038 | 0.517 ± 0.045 | 1.000 ± 0.000 | 0.241 ± 0.014 | 13.7 | 100% | 607 | 1.00 | 1.00 |
| resynth, quantised, fitted model | 0.166 ± 0.084 | 0.573 ± 0.058 | 1.000 ± 0.000 | 0.222 ± 0.016 | 12.9 | 100% | 23 | 1.00 | 1.00 |
| resynth, Fitts, fitted model | 0.137 ± 0.064 | 0.624 ± 0.022 | 1.000 ± 0.000 | 0.198 ± 0.011 | 12.9 | 100% | 595 | 1.00 | 1.00 |
