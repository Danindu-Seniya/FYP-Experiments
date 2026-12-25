Dataset `sapimouse`, 116 people pooled over seeds [0, 1, 2], 20-movement probes, filter-aware attacker. 95% intervals from a bootstrap over people (5000 resamples).

| Filter | Top-1 | 95% interval |
| --- | --- | --- |
| raw (no filter) | 0.561 | 0.495 to 0.627 |
| noise 20 px / 20 ms (best baseline) | 0.250 | 0.194 to 0.312 |
| resynth (plugin default) | 0.082 | 0.056 to 0.111 |

| Difference | Top-1 points | 95% interval |
| --- | --- | --- |
| raw (no filter) minus noise 20 px / 20 ms (best baseline) | 0.311 | 0.258 to 0.365 |
| raw (no filter) minus resynth (plugin default) | 0.479 | 0.415 to 0.544 |
| noise 20 px / 20 ms (best baseline) minus resynth (plugin default) | 0.168 | 0.119 to 0.223 |
