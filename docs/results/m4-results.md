# M4 results: privacy, utility and humanness on real data

Run on 13 to 14 Dec 2026 at commit `72c1b3f`, 3 seeds. Raw data: `docs/data-manifest.txt`.
Full tables: `docs/results/m4/evaluate_*.md`, raw numbers in the JSON files beside them.

```bash
cd eval
python -m vpl_eval.experiments.evaluate --dataset sapimouse --root ../data/raw/sapimouse --seeds 0,1,2
python -m vpl_eval.experiments.evaluate --dataset balabit --root ../data/raw/balabit --seeds 0,1,2
python -m vpl_eval.experiments.intent_floor --dataset sapimouse --root ../data/raw/sapimouse
python -m vpl_eval.experiments.plot_tradeoff ../results/evaluate_sapimouse.json \
    --floor ../results/intent_floor_sapimouse.json --out ../docs/figures/m4-sapimouse.png
```

## Headline (SapiMouse, 83 people, 20-movement probes)

Re-synthesis cuts cross-session linkage by a filter-aware attacker from 56% to
8 to 10%. The best existing technique, Gaussian noise of 20 px and 20 ms, only reaches 25%.
Clicks stay exactly the same, so rage clicks, dead clicks and click heatmaps are untouched. The costs are a 17 to 19 px shift in the cursor-movement heatmap and, with Fitts durations, about 157 ms of error in time-to-click.

![SapiMouse results](../figures/m4-sapimouse.png)

| Filter | Aware top-1 (20 moves) | Aware top-1 (whole 1-min session) | Aware EER | Heatmap shift (px) | Time-to-click error (ms) |
| --- | --- | --- | --- | --- | --- |
| raw | 0.561 ± 0.018 | 0.663 ± 0.020 | 0.141 | 0.0 | 0 |
| rrweb throttle 50 ms | 0.422 ± 0.028 | 0.566 ± 0.035 | 0.169 | 4.4 | 7 |
| coarsen 50 ms / 8 px | 0.418 ± 0.018 | 0.518 ± 0.043 | 0.186 | 3.2 | 24 |
| resample 50 ms | 0.350 ± 0.017 | 0.434 ± 0.010 | 0.197 | 9.1 | 0 |
| noise 5 px / 5 ms | 0.302 ± 0.016 | 0.365 ± 0.030 | 0.216 | 1.2 | 5 |
| noise 20 px / 20 ms | 0.251 ± 0.020 | 0.289 ± 0.026 | 0.237 | 3.5 | 19 |
| **resynth, quantised durations** | **0.082 ± 0.008** | 0.137 ± 0.020 | 0.321 | 19.4 | 12 |
| resynth, Fitts durations | 0.087 ± 0.026 | 0.100 ± 0.020 | 0.311 | 19.0 | 158 |
| intent only (floor, see below) | 0.039 ± 0.008 | 0.048 ± 0.026 | | | |

Resynth rows use the pointing model fitted on held-out people. The default
literature model gives the same privacy within noise (0.079 to 0.099). Chance top-1 is 0.012.

## Findings

1. **A naive attacker makes every filter look perfect.** Without retraining, the
   attacker's top-1 falls to between 0.009 and 0.062 for *every* filter, including
   rrweb's own throttle. Once it retrains on filtered data it recovers between 0.25
   and 0.42 against the baselines. Reporting only the naive attacker would
   overstate protection by 5 to 45 times, which is the failure Hanisch et al. (PoPETs 2024)
   describe.
2. **Re-synthesis beats every baseline by about 3 times under the aware attacker,**
   and comes within about 2 times of the floor set by intent alone.
3. **The intent itself identifies people.** An attacker that sees only each
   movement's distance, direction and whether it ends in a click links 3.9%
   of SapiMouse probes (3 times chance). On Balabit's long desktop sessions it links 42%
   of 20-movement probes and 95% of whole sessions, because each person
   works with their own screen layout. No filter that keeps click positions can
   go below this floor. Protecting further means coarsening where people click,
   which analytics need.
4. **Fitts durations cost a lot of utility for no measurable privacy gain on real data.**
   Quantised durations are as private and keep time-to-click within 12 ms. The
   synthetic check in M2 suggested otherwise, which is why real data matters.
5. **Fitting the shared model on held-out people did not change privacy.** Its
   value is methodological: the model is never tuned on the people it protects.
6. **Humanness, two answers.** A BeCAPTCHA-style bot detector classifies 99 to 100%
   of movements as human for every filter, re-synthesis included. Its own sanity
   checks pass: it calls 99.9% of real held-out movements human and 0% of fresh
   function bots human. A detector trained for a specific filter tells filtered
   from raw movements almost perfectly (AUC 0.96 to 1.00) for *every* filter.
   Filtered traffic is therefore recognisable as filtered, but not as a bot. Because the site
   installs the filter, its bot detection should score raw movements in the
   browser before filtering (direction B in the novelty check).

## Balabit (7 people, hours of desktop use per session)

![Balabit results](../figures/m4-balabit.png)

Re-synthesis lowers 20-movement linkage from 0.88 to between 0.52 and 0.62 (chance 0.14),
against 0.74 for the best baseline. Whole sessions stay linkable (1.0) for every
filter, as the intent floor predicts (0.95). With 7 people and only 3 in the
population group, treat Balabit as a stress test, not a headline.

## Threats to validity

* SapiMouse logs come from a public mirror (`docs/datasets.md`). Re-run on the
  official zip before the final report.
* SapiMouse is a target-clicking game, not web browsing. The demo shop covers the web
  side qualitatively; a web dataset (ReMouse, if access comes through) would cover it quantitatively.
* There is one attacker family: a random forest on 26 kinematic features. A sequence
  model (after the IPD) may recover more.
* The function-bot detector is a reimplementation of the BeCAPTCHA-Mouse recipe,
  not the benchmark itself, whose licence needs a staff signature.
