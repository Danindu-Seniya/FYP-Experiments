# M2 results on synthetic users (pipeline check, not a finding)

Run on 13 Dec 2026 at commit `7fdbb3b`. Each value is the mean ± standard deviation over 3 seeds (0, 1, 2). Each seed is a new set of
20 synthetic users with 3 sessions each. Probes are 20 movements. Chance top-1 is 0.050.

```bash
cd eval
for s in 0 1 2; do python -m vpl_eval.experiments.compare --dataset synthetic --seed $s; done
```

| Filter | Naive top-1 | Aware top-1 | Aware EER | Pre-press error (px) | Samples kept |
| --- | --- | --- | --- | --- | --- |
| `identity` (raw) | 1.000 ± 0.000 | 1.000 ± 0.000 | 0.000 ± 0.000 | 0.0 | 100% |
| `throttle` | 0.242 ± 0.062 | 1.000 ± 0.000 | 0.000 ± 0.000 | 0.0 | 27% |
| `coarsen` | 0.558 ± 0.042 | 1.000 ± 0.000 | 0.000 ± 0.000 | 6.2 | 100% |
| `resample` | 0.275 ± 0.054 | 1.000 ± 0.000 | 0.000 ± 0.000 | 0.0 | 31% |
| `noise` | 0.267 ± 0.062 | 1.000 ± 0.000 | 0.000 ± 0.000 | 6.3 | 100% |
| `resynth` (quantised duration) | 0.075 ± 0.041 | 0.467 ± 0.062 | 0.131 ± 0.011 | 0.0 | 85% |
| `resynth` (Fitts duration) | 0.033 ± 0.012 | 0.033 ± 0.024 | 0.487 ± 0.068 | 0.0 | 67% |

Every filter kept all presses and releases unchanged.

## What this shows about the pipeline

* **A naive attacker overstates protection.** All four baselines cut naive top-1
  from 1.0 to between 0.24 and 0.56. A filter-aware attacker, which retrains on
  filtered data, links every probe again (top-1 1.0). This is the failure
  Hanisch et al. (PoPETs 2024) warn about, and it is why both attackers are
  always reported.
* **Re-synthesis removes the path signature.** With durations replaced by Fitts'
  law, the aware attacker drops to chance (0.033 vs 0.050) and EER is near 0.5.
* **Duration leaks.** With quantised durations the aware attacker still reaches
  0.47, because each person's speed survives in how long movements take.

## Why this is not a result

The synthetic users are built from the same minimum-jerk model that `resynth`
uses, and they differ in only six parameters. Real people differ in many more
ways. Real numbers come from SapiMouse and Balabit, run on a machine that can
download them (see the README).
