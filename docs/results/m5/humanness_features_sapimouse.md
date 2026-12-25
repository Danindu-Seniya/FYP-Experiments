Dataset `sapimouse`, filter `resynth:{"duration":"quantise","$population":true}`, seed 0. AUC 0.5 = indistinguishable from real movement, 1.0 = always detected.

| Feature on its own | AUC |
| --- | --- |
| turn_mean | 0.980 |
| turn_std | 0.965 |
| curvature_mean | 0.858 |
| sample_dt_mean | 0.854 |
| sample_dt_std | 0.816 |
| curvature_std | 0.755 |
| jerk_mean | 0.753 |
| a_min | 0.722 |
| v_std | 0.682 |
| v_max | 0.675 |

| Detector without | AUC |
| --- | --- |
| (nothing removed) | 1.000 |
| turn_mean | 1.000 |
| turn_mean, turn_std | 1.000 |
| turn_mean, turn_std, curvature_mean | 1.000 |
| turn_mean, turn_std, curvature_mean, sample_dt_mean | 0.999 |
| turn_mean, turn_std, curvature_mean, sample_dt_mean, sample_dt_std | 0.998 |
| turn_mean, turn_std, curvature_mean, sample_dt_mean, sample_dt_std, curvature_std | 0.998 |
