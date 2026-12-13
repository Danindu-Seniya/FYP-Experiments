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
eval/            Python: dataset loaders, linkage attacks, metrics, experiments
scripts/         dataset download
docs/            threat model, dataset register, schema, decision records
data/, results/  local only, not committed
```

Planned: `packages/rrweb-plugin` and `packages/demo` (M3).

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
```

Filters and their parameters: [docs/filters.md](docs/filters.md).

## Milestones (to the IPD, 28 Jan 2027)

| | By | Delivers |
| --- | --- | --- |
| M1 | 20 Dec 2026 | Skeleton, loaders, naive linkage attack, raw baseline |
| M2 | 3 Jan 2027 | Filters: noise, coarsening, resampling, rrweb sampling, minimum-jerk re-synthesis |
| M3 | 17 Jan 2027 | rrweb plugin and demo shop with raw vs protected replay |
| M4 | 25 Jan 2027 | Privacy, utility and humanness results for every filter |
