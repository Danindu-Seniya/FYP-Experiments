"""Why can a filter-aware detector tell re-synthesised movements from real ones?

M4 found that a detector trained for a filter separates its output from real
movement almost perfectly (AUC about 1). This experiment says which movement
features give it away: the AUC of each feature on its own, then the AUC of the
full detector after removing the most telling features one by one.

    python -m vpl_eval.experiments.humanness_features --dataset sapimouse \
        --root ../data/raw/sapimouse
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score

from vpl_eval.bridge import REPO_ROOT, apply_transform
from vpl_eval.datasets import LOADERS
from vpl_eval.experiments.compare import parse_filters
from vpl_eval.features import FEATURE_NAMES, movement_features
from vpl_eval.humanness import _human_movements
from vpl_eval.population import fit_population
from vpl_eval.splits import split_users


def _feats(sessions, rng, cap: int = 20000) -> np.ndarray:
    X = np.vstack([movement_features(t, x, y, p) for t, x, y, p in _human_movements(sessions)])
    return X[rng.choice(len(X), cap, replace=False)] if len(X) > cap else X


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--dataset", required=True, choices=list(LOADERS))
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--filter", default='resynth:{"duration":"quantise","$population":true}')
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--drop", type=int, default=6, help="how many top features to remove in turn")
    p.add_argument("--out", type=Path, default=REPO_ROOT / "results")
    args = p.parse_args(argv)

    sessions = LOADERS[args.dataset](args.root)
    pop, ev = split_users(sessions, 0.3, args.seed)
    enrol_like = [s for s in pop if s.meta.get("split", "enrol") == "enrol"]
    model = {k: v for k, v in fit_population(enrol_like).items() if not k.startswith("_")}
    ((name, params),) = parse_filters(args.filter)
    prm = dict(params)
    if prm.pop("$population", False):
        prm = {**model, **prm}
    rng = np.random.default_rng(args.seed)
    # Train on the population group, test on the evaluation group (other people).
    a, b = _feats(pop, rng), _feats(apply_transform(pop, name, args.seed + 2000, prm), rng)
    c, d = _feats(ev, rng), _feats(apply_transform(ev, name, args.seed, prm), rng)
    y_test = np.r_[np.ones(len(c)), np.zeros(len(d))]
    X_test = np.vstack([c, d])

    single = {}
    for i, f in enumerate(FEATURE_NAMES):
        auc = roc_auc_score(y_test, X_test[:, i])
        single[f] = float(max(auc, 1 - auc))
    ranked = sorted(single, key=single.get, reverse=True)

    def detector_auc(cols: list[int]) -> float:
        m = RandomForestClassifier(
            n_estimators=200, min_samples_leaf=2, n_jobs=-1, random_state=args.seed
        )
        m.fit(np.vstack([a, b])[:, cols], np.r_[np.ones(len(a)), np.zeros(len(b))])
        return float(roc_auc_score(y_test, m.predict_proba(X_test[:, cols])[:, 1]))

    dropped: list[str] = []
    steps = [{"removed": [], "auc": detector_auc(list(range(len(FEATURE_NAMES))))}]
    for f in ranked[: args.drop]:
        dropped.append(f)
        cols = [i for i, g in enumerate(FEATURE_NAMES) if g not in dropped]
        steps.append({"removed": list(dropped), "auc": detector_auc(cols)})
        print(f"  without {dropped}: AUC {steps[-1]['auc']:.3f}", file=sys.stderr)

    lines = [
        f"Dataset `{args.dataset}`, filter `{args.filter}`, seed {args.seed}. "
        "AUC 0.5 = indistinguishable from real movement, 1.0 = always detected.",
        "",
        "| Feature on its own | AUC |",
        "| --- | --- |",
        *(f"| {f} | {single[f]:.3f} |" for f in ranked[:10]),
        "",
        "| Detector without | AUC |",
        "| --- | --- |",
        *(f"| {', '.join(s['removed']) or '(nothing removed)'} | {s['auc']:.3f} |" for s in steps),
    ]
    args.out.mkdir(parents=True, exist_ok=True)
    stem = args.out / f"humanness_features_{args.dataset}"
    stem.with_suffix(".json").write_text(
        json.dumps({"filter": args.filter, "single": single, "steps": steps}, indent=2)
    )
    stem.with_suffix(".md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
