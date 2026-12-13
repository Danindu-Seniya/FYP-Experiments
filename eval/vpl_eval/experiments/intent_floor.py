"""How much identity is in the intent alone?

Re-synthesis keeps each movement's intent (where it starts and ends, and when
it ends), because analytics need it. This experiment trains the attacker on raw
data but lets it see only intent features: distance, direction and whether the
movement ends in a click. Whatever it still achieves is a floor that no
intent-preserving filter can go below.

    python -m vpl_eval.experiments.intent_floor --dataset sapimouse --root ../data/raw/sapimouse
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from vpl_eval.attacks import LinkageAttack, evaluate_linkage, probe_log_proba
from vpl_eval.bridge import REPO_ROOT
from vpl_eval.datasets import LOADERS
from vpl_eval.splits import split_sessions, split_users

INTENT = ("straight_distance", "dir_sin", "dir_cos", "ends_in_press")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--dataset", required=True, choices=list(LOADERS))
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--seeds", default="0,1,2")
    p.add_argument("--window", type=int, default=20)
    p.add_argument("--trees", type=int, default=200)
    p.add_argument("--out", type=Path, default=REPO_ROOT / "results")
    args = p.parse_args(argv)

    sessions = LOADERS[args.dataset](args.root)
    rows = []
    for seed in (int(s) for s in args.seeds.split(",")):
        _, ev = split_users(sessions, 0.3, seed)  # same evaluation group as evaluate.py
        split = split_sessions(ev)
        attack = LinkageAttack(n_estimators=args.trees, seed=seed, features=INTENT).fit(split.enrol)
        lp = probe_log_proba(attack, split.probe)
        for k in (args.window, None):
            r = evaluate_linkage(attack, split.probe, k, lp)
            rows.append({"seed": seed, **r.to_dict()})
            print(
                f"  seed {seed} window={k or 'all'} intent-only top1={r.top1:.3f}", file=sys.stderr
            )
    args.out.mkdir(parents=True, exist_ok=True)
    out = args.out / f"intent_floor_{args.dataset}.json"
    out.write_text(
        json.dumps({"dataset": args.dataset, "features": INTENT, "rows": rows}, indent=2)
    )
    print(f"wrote {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
