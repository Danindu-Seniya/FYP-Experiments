# M5: how strong is the evidence, and where does identity still leak?

Run on 25 Dec 2026 on the M4 data, filters and splits (3 seeds, 20-movement
probes, filter-aware attacker unless stated). Raw numbers: `docs/results/m5/`.
No new research scope: these runs test the M4 claims rather than add new ones.

```bash
cd eval
python -m vpl_eval.experiments.headline_ci --dataset sapimouse --root ../data/raw/sapimouse
python -m vpl_eval.experiments.leakage --dataset sapimouse --root ../data/raw/sapimouse
python -m vpl_eval.experiments.leakage --dataset balabit --root ../data/raw/balabit
python -m vpl_eval.experiments.humanness_features --dataset sapimouse --root ../data/raw/sapimouse
python -m vpl_eval.audit --dataset sapimouse --root ../data/raw/sapimouse
```

## 1. The headline holds across people, not just across seeds

M4 reported mean ± SD over three seeds, which shows run-to-run spread but not
how much the result depends on which people are in the data. A bootstrap over
people (5,000 resamples; all of a resampled person's probe windows come along)
gives 95% intervals. SapiMouse, 116 people pooled over the three seeds:

| Filter | Top-1 | 95% interval |
| --- | --- | --- |
| raw | 0.561 | 0.495 to 0.627 |
| noise 20 px / 20 ms (best baseline) | 0.250 | 0.194 to 0.312 |
| re-synthesis (plugin default) | 0.082 | 0.056 to 0.111 |

Re-synthesis beats the best baseline by 16.8 points (95% interval 11.9 to
22.3), so the M4 claim does not depend on a lucky draw of people.

## 2. The regenerated path carries no identity. What is left is what the filter keeps on purpose

The filter-aware attacker was retrained four times on each filter's output,
seeing only some movement features:

* **intent**: distance, direction, ends in a click (kept for analytics);
* **intent+timing**: plus duration and sample count (kept, quantised, for time-to-click);
* **all**: all 26 features, as in M4;
* **path**: the other 20 (speed, acceleration, jerk, curvature, sampling).

SapiMouse (chance 0.012):

| Filter | intent | intent+timing | all | path |
| --- | --- | --- | --- | --- |
| raw | 0.039 | 0.209 | 0.561 | 0.574 |
| re-synthesis (default) | 0.040 | 0.081 | 0.082 | 0.059 |

Balabit (7 people, chance 0.143):

| Filter | intent | intent+timing | all | path |
| --- | --- | --- | --- | --- |
| raw | 0.421 | 0.732 | 0.877 | 0.830 |
| re-synthesis (default) | 0.444 | 0.573 | 0.573 | 0.396 |

On both datasets, an attacker that sees every feature of a re-synthesised
movement does no better than one that sees only its intent and timing (0.082
vs 0.081; 0.573 vs 0.573). The path the filter draws adds nothing an attacker
can use; all the remaining linkage comes from where and when people move, which
the filter keeps for analytics. On raw data the path is where most identity
sits (path-only 0.574 against intent-only 0.039 on SapiMouse).

Timing adds about 4 points on SapiMouse and 13 on Balabit above intent alone.
This answers the Balabit gap left open in M4 (0.57 against an intent floor of
0.42): it is timing plus intent, not the path.

## 3. Ablation: which parts of re-synthesis matter for privacy

| Variant | SapiMouse all | Balabit all |
| --- | --- | --- |
| default (50 ms duration quantum) | 0.082 ± 0.008 | 0.573 ± 0.058 |
| original durations | 0.084 ± 0.017 | 0.599 ± 0.034 |
| Fitts durations | 0.087 ± 0.026 | 0.624 ± 0.022 |
| 250 ms duration quantum | 0.080 ± 0.025 | 0.577 ± 0.051 |
| no per-movement variation (no bow, skew, tremor) | 0.081 ± 0.016 | 0.580 ± 0.033 |

Everything is within seed noise. Replacing the path with the shared model is
what does the work. The per-movement variation does nothing for privacy; its
job is to look human (section 5). How duration is handled barely matters.

**Why Fitts durations do not remove timing on real data.** A movement cannot
start before the previous sample, often the release of a click. When that gap
is shorter than the Fitts duration, the filter uses the gap, which is the
person's own click-to-move delay. This happens to about 40% of movements on
both datasets (Balabit 43%, SapiMouse 39%), against under 10% for quantised
durations. It explains why M2's synthetic check, where gaps were long, made
Fitts look much better than it is.

**Negative result: closing the timing gap.** Two fixes were tried on an
experimental branch and dropped:

* rounding the capped gap down to 250 ms or 1 s before using it: Balabit all
  0.557 and 0.590, SapiMouse 0.075 and 0.087, no better than the default;
* short Fitts durations (intercept 0, slope 60 ms), so the cap almost never
  applies: timing then adds nothing (Balabit intent 0.564, intent+timing 0.550),
  but intent measured on the output rises because very short movements fall
  below the attacker's segmentation threshold, and overall linkage stays at
  0.519 ± 0.032 (`m5/short_fitts_balabit.md`).

Going clearly below about 0.5 on Balabit would mean moving or coarsening where
and when people click, which the analytics this project protects depend on.
With 7 people, Balabit stays a stress test.

## 4. Auditing a site's own recordings

The project promises to measure re-identification risk, not only reduce it. The
experiments do that for research datasets; `python -m vpl_eval.audit` now does it
for recordings a site already holds: one folder per pseudonymous person, one
rrweb JSON file per session. It reads only cursor events and runs the same
attacker on the raw data and, retrained, on the plugin's output. On SapiMouse
(118 people, `m5/audit_sapimouse.md`):

| Stage | Whole sessions linked | 20-movement windows | Chance |
| --- | --- | --- | --- |
| raw | 57.6% | 49.8% | 0.8% |
| plugin default, filter-aware attacker | 5.9% | 4.9% | 0.8% |

## 5. Why a filter-aware detector still spots filtered movement

M4 found a detector trained for re-synthesis separates its output from real
movement with AUC about 1. Looking at single features, turning angle (0.98),
curvature (0.86) and sampling intervals (0.85) separate best: real cursor
paths turn and jitter at the pixel level in ways a smooth model does not.
But removing the six most telling features still leaves AUC 0.998
(`m5/humanness_features_sapimouse.md`), so the difference is spread over many
features and no parameter tweak will hide it. This stays a limitation. It
matters less than it sounds, because the site installs the filter and can run
bot detection on raw movement in the browser first; a generic bot detector
already accepts filtered movement as human (M4).
