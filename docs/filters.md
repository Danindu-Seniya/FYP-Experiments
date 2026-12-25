# Filters

All filters live in `packages/core/src/transforms/` and are called from Python
through `vpl-transform` (see `docs/decisions/0001`). Every filter keeps these
rules, and `packages/core/test/transforms.test.ts` checks them for each one:

* press and release samples are unchanged (click position and time);
* output samples stay in time order;
* the same seed gives the same output, and the input is never modified.

| Filter | What it does | Parameters (default) | Source |
| --- | --- | --- | --- |
| `identity` | Copy, the raw condition | none | |
| `throttle` | rrweb's own `sampling.mousemove`: keep a move only every `waitMs`; always keep the move before a press | `waitMs` (50) | rrweb record options |
| `coarsen` | Floor move times to buckets and positions to a grid | `bucketMs` (50), `gridPx` (8) | Koch and Federrath, 2024 |
| `resample` | Linear interpolation of each movement at a fixed rate | `intervalMs` (50), `pauseMs` (300) | Raju et al., 2025; Nair et al., 2024 |
| `noise` | Gaussian noise on move positions and times | `sigmaPx` (5), `sigmaMs` (5) | Leiva et al., 2021 |
| `resynth` | Keep each movement's intent and regenerate its path from a shared minimum-jerk model | see below | this project |

## resynth

For each movement (a run of moves ending at a press or a 300 ms pause):

1. **Kept (intent):** start point, end point, end time, whether it ends in a press.
2. **Duration:** `duration` = `keep` (original), `quantise` (rounded to
   `quantumMs`, default) or `fitts` (MT = `fittsA` + `fittsB` x log2(D / `fittsWidthPx` + 1),
   defaults 150 ms, 120 ms, 32 px). The end time is fixed, so click and funnel
   timing do not move; the start shifts instead and the resting cursor emits nothing.
   A movement cannot start before the previous sample, often a click's release.
   When that gap is shorter than the new duration, the gap becomes the duration.
   Under `fitts` this happens to about 40% of real movements, so `fitts` is not
   free of the person's timing on real data (see `docs/results/m5-evidence.md`).
3. **Path:** minimum-jerk profile s(u) = 10u^3 - 15u^4 + 6u^5 (Flash and Hogan,
   1985) along the straight line, plus a sideways bow (`bowSd` 0.06 of the
   distance), a velocity-peak shift (`skewSd` 0.12) and tremor (`tremorPx` 0.6).
   These are drawn fresh for every movement from population-level values, so
   they vary like human movement but say nothing about the person.
4. **Sampling:** fixed `intervalMs` (16) with `intervalJitterMs` (1) of jitter.

The defaults come from the motor-control literature. `eval/vpl_eval/population.py`
fits them (plus `skewMean`) on people held out of the attack's evaluation; on
SapiMouse the fitted and default models give the same privacy (see
`docs/results/m4-results.md`).

Recommended setting from M4: `duration: "quantise"`. On real data it is as
private as `fitts` and keeps time-to-click within about 12 ms (`fitts`: about 157 ms).

Known limits: sub-movements and overshoot are not modelled. A detector trained
for this filter can tell its output from real movement (AUC 1.0), although a
generic bot detector accepts it as human.

![Raw and filtered paths](figures/m2-paths-synthetic.png)
