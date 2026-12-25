# FYP Experiments: behavioural privacy layer for session replay

Final year project, BEng (Hons) Software Engineering, University of Westminster (2026/27).

Session-replay tools mask names and typed text, but the cursor path itself can
identify a person. This project builds an open-source layer for
[rrweb](https://github.com/rrweb-io/rrweb) that measures that risk and reduces it
in the browser: it keeps the intent of each movement (start, target, click time,
duration) and regenerates the path from a shared pointing model, then checks that
heatmaps, rage and dead clicks, funnel timing and bot detection still work.

**Research question.** Does replacing the motor signature of cursor movements with
a shared pointing model reduce cross-session and cross-site re-identification more
than noise-based obfuscation, while preserving analytics utility and passing
behavioural bot detection?

Public datasets only. The project never infers stress, emotion or any personal attribute.

## Layout

```text
packages/core/   TypeScript: trajectory schema, segmentation, transforms, vpl-transform CLI
packages/rrweb-plugin/  wraps rrweb's emit and filters cursor events before upload; analytics helpers
packages/demo/   fictional shop recorded with rrweb; raw vs protected replay, heatmaps, rage clicks
eval/            Python: dataset loaders, linkage attacks, metrics, experiments
scripts/         dataset download
docs/            threat model, dataset register, schema, decision records
data/, results/  local only, not committed
```

## Quick start

Needs Node 20+ and Python 3.11+.

```bash
npm install && npm run build && npm test          # TypeScript core
cd eval && python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]" && pytest                 # Python harness

# Pipeline check on synthetic users (not a result)
python -m vpl_eval.experiments.linkage --dataset synthetic

# Every filter against naive and filter-aware attackers
python -m vpl_eval.experiments.compare --dataset synthetic
pip install -e ".[plots]" && python -m vpl_eval.experiments.plot_paths

# Baseline on real data
python ../scripts/download_data.py sapimouse balabit
python -m vpl_eval.experiments.linkage --dataset sapimouse --root ../data/raw/sapimouse
python -m vpl_eval.experiments.linkage --dataset balabit --root ../data/raw/balabit
python -m vpl_eval.experiments.compare --dataset sapimouse --root ../data/raw/sapimouse

# Full M4 evaluation (privacy, utility, humanness), about 15 min per dataset
python -m vpl_eval.experiments.evaluate --dataset sapimouse --root ../data/raw/sapimouse --seeds 0,1,2
```

If the SapiMouse host is unreachable, `python ../scripts/download_data.py sapimouse-mirror`
fetches a public copy; see `docs/datasets.md`.

Filters and their parameters: [docs/filters.md](docs/filters.md).

## Results so far (M4)

On SapiMouse (83 people, 3 seeds), re-synthesis cuts cross-session linkage by a
filter-aware attacker from 56% to 8% for 20-movement probes. The best existing
technique reaches 25%. Clicks are unchanged. Details, Balabit, limits:
[docs/results/m4-results.md](docs/results/m4-results.md).

The shipped plugin passes its contract on every real session (236 SapiMouse,
65 Balabit: clicks and all non-cursor events unchanged, `identity` lossless) and
costs about 2 ms of CPU per minute of recording:
[docs/results/plugin-real-data.md](docs/results/plugin-real-data.md).

![M4 SapiMouse](docs/figures/m4-sapimouse.png)

Where identity still leaks, which parts of the filter matter, 95% intervals
across people and why a filter-aware detector still spots filtered movement:
[docs/results/m5-evidence.md](docs/results/m5-evidence.md).

## Auditing your own recordings

```bash
cd eval
# recordings/<pseudonymous person>/<session>.json, each an rrweb event array
python -m vpl_eval.audit --root recordings/ --out audit.md
```

The audit reads only cursor events. It reports how many sessions an attacker
links to the right person on the raw data, and on the plugin's output with an
attacker retrained for it.

## Using the plugin

```ts
import { record } from 'rrweb';
import { createCursorPrivacy } from '@vpl/rrweb-plugin';

const privacy = createCursorPrivacy(); // resynth with quantised durations
record({ emit: privacy.wrap((event) => upload(event)), sampling: { mousemove: 50 } });
addEventListener('pagehide', () => privacy.flush());
```

Mouse moves are held until each movement ends (a press, a 300 ms pause or 5 s),
filtered, and packed back into the same rrweb events. Everything else passes
through unchanged, and clicks keep their exact position and time.

## Demo

```bash
npm install && npm run build
npm run dev -w @vpl/demo          # http://127.0.0.1:5173
```

Shop for a bit, check out, then press "Stop recording and compare". You'll see the
same visit replayed raw and protected, with heatmaps and click metrics.

![Demo](docs/figures/m3-demo.png)

## Milestones (to the IPD, 28 Jan 2027)

| | By | Delivers |
| --- | --- | --- |
| M1 | 20 Dec 2026 | Skeleton, loaders, naive linkage attack, raw baseline |
| M2 | 3 Jan 2027 | Filters: noise, coarsening, resampling, rrweb sampling, minimum-jerk re-synthesis |
| M3 | 17 Jan 2027 | rrweb plugin and demo shop with raw vs protected replay |
| M4 | 25 Jan 2027 | Privacy, utility and humanness results for every filter |
