"""Where does identity still leak after filtering? Ablation and leakage split.

For each filter, the filter-aware attacker is retrained on filtered enrolment
data four times, each time seeing a different group of movement features:

* ``intent``: distance, direction, ends in a click. Re-synthesis keeps these
  on purpose, because analytics need them.
* ``intent+timing``: intent plus duration and sample count. Re-synthesis keeps
  a quantised duration so time-to-click analytics still work.
* ``all``: all 26 features, as in M4.
* ``path``: the 20 features that are neither intent nor timing (speed,
  acceleration, jerk, curvature, sampling). Some of them still depend on
  distance and duration, so this group is not free of intent.

If ``all`` is no better than ``intent+timing`` on a filter's output, the
regenerated path itself carries no identity: what is left comes from what
the filter keeps on purpose. The filter list doubles as an ablation of
re-synthesis (duration handling, per-movement variation, a coarser duration
quantum).

    python -m vpl_eval.experiments.leakage --dataset balabit --root ../data/raw/balabit
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

from vpl_eval.attacks import LinkageAttack, evaluate_linkage, probe_log_proba
from vpl_eval.bridge import REPO_ROOT, apply_transform
from vpl_eval.datasets import LOADERS
from vpl_eval.experiments.compare import parse_filters
from vpl_eval.experiments.linkage import _git_commit
from vpl_eval.features import FEATURE_NAMES
from vpl_eval.population import fit_population
from vpl_eval.splits import split_sessions, split_users

INTENT = ("straight_distance", "dir_sin", "dir_cos", "ends_in_press")
TIMING = ("duration_ms", "n_samples")
GROUPS: dict[str, tuple[str, ...] | None] = {
    "intent": INTENT,
    "intent+timing": INTENT + TIMING,
    "all": None,
    "path": tuple(f for f in FEATURE_NAMES if f not in INTENT + TIMING),
}

DEFAULT_FILTERS = ",".join(
    [
        "identity",
        'resynth:{"duration":"quantise","$population":true}',
        'resynth:{"duration":"keep","$population":true}',
        'resynth:{"duration":"fitts","$population":true}',
        'resynth:{"duration":"quantise","quantumMs":250,"$population":true}',
        'resynth:{"duration":"quantise","bowSd":0,"skewSd":0,"tremorPx":0,"$population":true}',
    ]
)

LABELS = {
    "identity": "raw (no filter)",
    'resynth:{"duration":"quantise","$population":true}': "resynth (default: 50 ms quantum)",
    'resynth:{"duration":"keep","$population":true}': "resynth, original durations",
    'resynth:{"duration":"fitts","$population":true}': "resynth, Fitts durations",
    'resynth:{"duration":"quantise","quantumMs":250,"$population":true}': (
        "resynth, 250 ms quantum"
    ),
    'resynth:{"duration":"quantise","bowSd":0,"skewSd":0,"tremorPx":0,"$population":true}': (
        "resynth, no per-movement variation"
    ),
}


def _spec(name: str, params: dict[str, object]) -> str:
    return name + (":" + json.dumps(params, separators=(",", ":")) if params else "")


def run_seed(sessions, filters, seed: int, trees: int, window: int) -> list[dict]:
    pop, ev = split_users(sessions, 0.3, seed)
    enrol_like = [s for s in pop if s.meta.get("split", "enrol") == "enrol"]
    model = {k: v for k, v in fit_population(enrol_like).items() if not k.startswith("_")}
    split = split_sessions(ev)
    rows = []
    for name, params in filters:
        spec = _spec(name, params)
        p = dict(params)
        if p.pop("$population", False):
            p = {**model, **p}
        t0 = time.time()
        probe_f = apply_transform(split.probe, name, seed, p)
        enrol_f = apply_transform(split.enrol, name, seed + 1000, p)
        row: dict = {"filter": spec, "label": LABELS.get(spec, spec), "seed": seed}
        for group, cols in GROUPS.items():
            attack = LinkageAttack(n_estimators=trees, seed=seed, features=cols).fit(enrol_f)
            lp = probe_log_proba(attack, probe_f)
            for k, key in ((window, f"w{window}"), (None, "all")):
                r = evaluate_linkage(attack, probe_f, k, lp)
                row[f"{group}_top1_{key}"] = r.top1
            row["chance_top1"] = r.chance_top1
        rows.append(row)
        print(
            f"  seed {seed} {row['label']:36s} "
            + "  ".join(f"{g}={row[f'{g}_top1_w{window}']:.3f}" for g in GROUPS)
            + f"  ({time.time() - t0:.0f}s)",
            file=sys.stderr,
        )
    return rows


def summarise(rows: list[dict]) -> list[dict]:
    out = []
    for spec in dict.fromkeys(r["filter"] for r in rows):
        rs = [r for r in rows if r["filter"] == spec]
        s = {"filter": spec, "label": rs[0]["label"], "seeds": len(rs)}
        for k, v in rs[0].items():
            if isinstance(v, float):
                vals = np.array([r[k] for r in rs], dtype=float)
                s[k] = float(np.nanmean(vals))
                s[k + "_sd"] = float(np.nanstd(vals))
        out.append(s)
    return out


def to_markdown(meta: dict, summary: list[dict], window: int) -> str:
    lines = [
        f"Dataset `{meta['dataset']}`, {len(meta['seeds'])} seed(s), {window}-movement probes, "
        f"commit `{meta['commit']}`. Filter-aware top-1, mean ± SD over seeds. "
        f"Chance top-1 = {summary[0]['chance_top1']:.3f}.",
        "",
        "| Filter | " + " | ".join(f"Attacker sees {g}" for g in GROUPS) + " |",
        "| --- |" + " --- |" * len(GROUPS),
    ]
    for s in summary:
        cells = [
            f"{s[f'{g}_top1_w{window}']:.3f} ± {s[f'{g}_top1_w{window}_sd']:.3f}" for g in GROUPS
        ]
        lines.append(f"| {s['label']} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--dataset", required=True, choices=list(LOADERS))
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--filters", default=DEFAULT_FILTERS)
    p.add_argument("--seeds", default="0,1,2")
    p.add_argument("--window", type=int, default=20)
    p.add_argument("--trees", type=int, default=200)
    p.add_argument("--out", type=Path, default=REPO_ROOT / "results")
    args = p.parse_args(argv)

    started = time.time()
    sessions = LOADERS[args.dataset](args.root)
    filters = parse_filters(args.filters)
    seeds = [int(s) for s in args.seeds.split(",")]
    rows = [r for seed in seeds for r in run_seed(sessions, filters, seed, args.trees, args.window)]
    summary = summarise(rows)
    meta = {
        "experiment": "leakage",
        "dataset": args.dataset,
        "seeds": seeds,
        "window_movements": args.window,
        "trees": args.trees,
        "commit": _git_commit(),
        "seconds": round(time.time() - started, 1),
        "groups": {g: (list(c) if c else "all") for g, c in GROUPS.items()},
    }
    args.out.mkdir(parents=True, exist_ok=True)
    stem = args.out / f"leakage_{args.dataset}"
    stem.with_suffix(".json").write_text(
        json.dumps({**meta, "summary": summary, "rows": rows}, indent=2)
    )
    stem.with_suffix(".md").write_text(to_markdown(meta, summary, args.window))
    print(f"wrote {stem}.json and .md", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
