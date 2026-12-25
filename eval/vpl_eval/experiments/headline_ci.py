"""95% confidence intervals for the headline linkage numbers.

The M4 tables give mean ± SD over three seeds, which shows run-to-run spread
but not how much the result depends on which people happen to be in the data.
This experiment keeps every probe window's outcome, then resamples *people*
(a cluster bootstrap: all windows of a resampled person come along), so the
intervals account for probes from one person being correlated. It also gives
an interval for the paired difference between two filters, which is the
comparison the research question asks about.

    python -m vpl_eval.experiments.headline_ci --dataset sapimouse --root ../data/raw/sapimouse
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

from vpl_eval.attacks import LinkageAttack, probe_log_proba
from vpl_eval.attacks.linkage import _windows
from vpl_eval.bridge import REPO_ROOT, apply_transform
from vpl_eval.datasets import LOADERS
from vpl_eval.experiments.compare import parse_filters
from vpl_eval.experiments.linkage import _git_commit
from vpl_eval.population import fit_population
from vpl_eval.splits import split_sessions, split_users

DEFAULT_FILTERS = ",".join(
    [
        "identity",
        'noise:{"sigmaPx":20,"sigmaMs":20}',
        'resynth:{"duration":"quantise","$population":true}',
    ]
)
LABELS = {
    "identity": "raw (no filter)",
    'noise:{"sigmaPx":20,"sigmaMs":20}': "noise 20 px / 20 ms (best baseline)",
    'resynth:{"duration":"quantise","$population":true}': "resynth (plugin default)",
}


def _spec(name: str, params: dict[str, object]) -> str:
    return name + (":" + json.dumps(params, separators=(",", ":")) if params else "")


def window_hits(attack: LinkageAttack, probes, k: int | None) -> list[tuple[str, int, int]]:
    """(person, window index, 1 if ranked first) for every probe window."""
    users = attack.users_
    assert users is not None
    index = {u: i for i, u in enumerate(users)}
    out = []
    for s, lp in zip(probes, probe_log_proba(attack, probes), strict=True):
        if s.user_id not in index:
            continue
        true = index[s.user_id]
        for j, w in enumerate(_windows(lp, k)):
            scores = w.mean(axis=0)
            out.append((s.user_id, j, int(np.sum(scores >= scores[true]) == 1)))
    return out


def cluster_bootstrap(
    hits: dict[str, dict[str, list[int]]], specs: list[str], n_boot: int, seed: int
) -> np.ndarray:
    """Top-1 per (bootstrap sample, filter), resampling people with replacement.

    ``hits[spec][person]`` lists that person's window outcomes, pooled over seeds."""
    people = sorted(hits[specs[0]])
    rng = np.random.default_rng(seed)
    sums = np.array([[sum(hits[s][p]) for s in specs] for p in people], dtype=float)
    counts = np.array([[len(hits[s][p]) for s in specs] for p in people], dtype=float)
    out = np.empty((n_boot, len(specs)))
    for b in range(n_boot):
        pick = rng.integers(0, len(people), len(people))
        out[b] = sums[pick].sum(0) / np.maximum(counts[pick].sum(0), 1)
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--dataset", required=True, choices=list(LOADERS))
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--filters", default=DEFAULT_FILTERS)
    p.add_argument("--seeds", default="0,1,2")
    p.add_argument("--window", type=int, default=20)
    p.add_argument("--trees", type=int, default=200)
    p.add_argument("--boot", type=int, default=5000)
    p.add_argument("--out", type=Path, default=REPO_ROOT / "results")
    args = p.parse_args(argv)

    started = time.time()
    sessions = LOADERS[args.dataset](args.root)
    filters = parse_filters(args.filters)
    specs = [_spec(n, prm) for n, prm in filters]
    seeds = [int(s) for s in args.seeds.split(",")]
    # People differ between seeds (each seed draws its own population group), so
    # a person's outcomes are pooled over the seeds in which they were evaluated.
    hits: dict[str, dict[str, list[int]]] = {s: {} for s in specs}
    for seed in seeds:
        pop, ev = split_users(sessions, 0.3, seed)
        enrol_like = [s for s in pop if s.meta.get("split", "enrol") == "enrol"]
        model = {k: v for k, v in fit_population(enrol_like).items() if not k.startswith("_")}
        split = split_sessions(ev)
        for (name, params), spec in zip(filters, specs, strict=True):
            prm = dict(params)
            if prm.pop("$population", False):
                prm = {**model, **prm}
            probe_f = apply_transform(split.probe, name, seed, prm)
            enrol_f = apply_transform(split.enrol, name, seed + 1000, prm)
            attack = LinkageAttack(n_estimators=args.trees, seed=seed).fit(enrol_f)
            h = window_hits(attack, probe_f, args.window)
            for person, _, hit in h:
                hits[spec].setdefault(person, []).append(hit)
            print(
                f"  seed {seed} {LABELS.get(spec, spec):36s} top1={np.mean([x[2] for x in h]):.3f}",
                file=sys.stderr,
            )

    # Only people evaluated under every filter (all of them, in practice).
    common = set.intersection(*(set(hits[s]) for s in specs))
    hits = {s: {p: hits[s][p] for p in common} for s in specs}
    boot = cluster_bootstrap(hits, specs, args.boot, seed=0)
    point = [
        sum(sum(v) for v in hits[s].values()) / sum(len(v) for v in hits[s].values()) for s in specs
    ]
    rows = []
    for i, s in enumerate(specs):
        lo, hi = np.percentile(boot[:, i], [2.5, 97.5])
        rows.append({"filter": s, "label": LABELS.get(s, s), "top1": point[i], "ci95": [lo, hi]})
    diffs = []
    for i in range(len(specs)):
        for j in range(i + 1, len(specs)):
            d = boot[:, i] - boot[:, j]
            lo, hi = np.percentile(d, [2.5, 97.5])
            diffs.append(
                {
                    "a": LABELS.get(specs[i], specs[i]),
                    "b": LABELS.get(specs[j], specs[j]),
                    "difference": point[i] - point[j],
                    "ci95": [lo, hi],
                }
            )
    meta = {
        "experiment": "headline_ci",
        "dataset": args.dataset,
        "seeds": seeds,
        "window_movements": args.window,
        "trees": args.trees,
        "bootstrap": args.boot,
        "people": len(common),
        "windows_per_filter": {
            LABELS.get(s, s): sum(len(v) for v in hits[s].values()) for s in specs
        },
        "commit": _git_commit(),
        "seconds": round(time.time() - started, 1),
    }
    lines = [
        f"Dataset `{args.dataset}`, {len(common)} people pooled over seeds {seeds}, "
        f"{args.window}-movement probes, filter-aware attacker. 95% intervals from a "
        f"bootstrap over people ({args.boot} resamples).",
        "",
        "| Filter | Top-1 | 95% interval |",
        "| --- | --- | --- |",
        *(
            f"| {r['label']} | {r['top1']:.3f} | {r['ci95'][0]:.3f} to {r['ci95'][1]:.3f} |"
            for r in rows
        ),
        "",
        "| Difference | Top-1 points | 95% interval |",
        "| --- | --- | --- |",
        *(
            f"| {d['a']} minus {d['b']} | {d['difference']:.3f} | "
            f"{d['ci95'][0]:.3f} to {d['ci95'][1]:.3f} |"
            for d in diffs
        ),
    ]
    args.out.mkdir(parents=True, exist_ok=True)
    stem = args.out / f"headline_ci_{args.dataset}"
    stem.with_suffix(".json").write_text(
        json.dumps({**meta, "rows": rows, "differences": diffs}, indent=2)
    )
    stem.with_suffix(".md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
