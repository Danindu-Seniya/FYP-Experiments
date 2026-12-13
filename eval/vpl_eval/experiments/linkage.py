"""Linkage experiment: how often is a probe linked to the right person?

Examples (from eval/):
    python -m vpl_eval.experiments.linkage --dataset synthetic
    python -m vpl_eval.experiments.linkage --dataset sapimouse --root ../data/raw/sapimouse
    python -m vpl_eval.experiments.linkage --dataset balabit --root ../data/raw/balabit \
        --transform identity --windows 5,10,20,50

Writes a JSON file to results/ with the config, the git commit and one row per
(condition, window size).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

from vpl_eval.attacks import LinkageAttack, evaluate_linkage, probe_log_proba
from vpl_eval.bridge import REPO_ROOT, apply_transform
from vpl_eval.datasets import LOADERS
from vpl_eval.splits import STRATEGIES, split_sessions
from vpl_eval.synthetic import make_dataset


def _git_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT, capture_output=True, text=True
        )
        return out.stdout.strip() or "unknown"
    except OSError:
        return "unknown"


def _parse_windows(text: str) -> list[int | None]:
    return [None if w.strip() == "all" else int(w) for w in text.split(",") if w.strip()]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--dataset", required=True, choices=[*LOADERS, "synthetic"])
    p.add_argument("--root", type=Path, help="dataset folder (not needed for synthetic)")
    p.add_argument("--transform", default="identity")
    p.add_argument("--split", default="auto", choices=STRATEGIES)
    p.add_argument("--windows", default="5,10,20,all", help="movements per probe; 'all' = whole")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--trees", type=int, default=300)
    p.add_argument("--out", type=Path, default=REPO_ROOT / "results")
    args = p.parse_args(argv)

    started = time.time()
    if args.dataset == "synthetic":
        sessions = make_dataset(seed=args.seed)
    else:
        if args.root is None:
            p.error("--root is required for real datasets")
        sessions = LOADERS[args.dataset](args.root)

    split = split_sessions(sessions, args.split)
    n_users = len({s.user_id for s in split.enrol})
    print(
        f"{args.dataset}: {len(sessions)} sessions, {n_users} users, split={split.strategy}, "
        f"{len(split.enrol)} enrol / {len(split.probe)} probe",
        file=sys.stderr,
    )

    raw_attack = LinkageAttack(n_estimators=args.trees, seed=args.seed).fit(split.enrol)
    if args.transform == "identity":
        conditions = {"raw": (raw_attack, split.probe)}
    else:
        probe_f = apply_transform(split.probe, args.transform, args.seed)
        enrol_f = apply_transform(split.enrol, args.transform, args.seed + 1)
        aware = LinkageAttack(n_estimators=args.trees, seed=args.seed).fit(enrol_f)
        conditions = {
            "raw": (raw_attack, split.probe),
            "naive": (raw_attack, probe_f),
            "aware": (aware, probe_f),
        }

    rows = []
    for name, (attack, probes) in conditions.items():
        lp = probe_log_proba(attack, probes)
        for k in _parse_windows(args.windows):
            r = evaluate_linkage(attack, probes, k, lp).to_dict()
            rows.append({"condition": name, **r})
            print(
                f"  {name:6s} window={k or 'all':>4}  top1={r['top1']:.3f}  top5={r['top5']:.3f}  "
                f"EER={r['eer']:.3f}  chance={r['chance_top1']:.3f}  probes={r['n_probes']}",
                file=sys.stderr,
            )

    args.out.mkdir(parents=True, exist_ok=True)
    out = args.out / f"linkage_{args.dataset}_{args.transform}_seed{args.seed}.json"
    out.write_text(
        json.dumps(
            {
                "experiment": "linkage",
                "dataset": args.dataset,
                "transform": args.transform,
                "split": split.strategy,
                "seed": args.seed,
                "trees": args.trees,
                "commit": _git_commit(),
                "seconds": round(time.time() - started, 1),
                "rows": rows,
            },
            indent=2,
        )
    )
    print(f"wrote {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
