"""Compare every filter: linkage under naive and aware attackers, plus intent checks.

Examples (from eval/):
    python -m vpl_eval.experiments.compare --dataset synthetic
    python -m vpl_eval.experiments.compare --dataset sapimouse --root ../data/raw/sapimouse
    python -m vpl_eval.experiments.compare --dataset balabit --root ../data/raw/balabit \
        --filters 'noise,resynth,resynth:{"duration":"fitts"}'

A filter is NAME or NAME:{json params}. Writes JSON and a Markdown table to results/.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from vpl_eval.attacks import LinkageAttack, evaluate_linkage
from vpl_eval.bridge import REPO_ROOT, apply_transform
from vpl_eval.datasets import LOADERS
from vpl_eval.experiments.linkage import _git_commit
from vpl_eval.intent import intent_report
from vpl_eval.splits import STRATEGIES, split_sessions
from vpl_eval.synthetic import make_dataset

DEFAULT_FILTERS = 'identity,throttle,coarsen,resample,noise,resynth,resynth:{"duration":"fitts"}'


def parse_filters(text: str) -> list[tuple[str, dict[str, object]]]:
    """Split on commas that are not inside a JSON object."""
    out, depth, cur = [], 0, ""
    for ch in text + ",":
        if ch == "," and depth == 0:
            if cur.strip():
                name, _, params = cur.strip().partition(":")
                out.append((name, json.loads(params) if params else {}))
            cur = ""
            continue
        depth += ch == "{"
        depth -= ch == "}"
        cur += ch
    return out


def label(name: str, params: dict[str, object]) -> str:
    return name + (" " + json.dumps(params, separators=(",", ":")) if params else "")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--dataset", required=True, choices=[*LOADERS, "synthetic"])
    p.add_argument("--root", type=Path)
    p.add_argument("--filters", default=DEFAULT_FILTERS)
    p.add_argument("--split", default="auto", choices=STRATEGIES)
    p.add_argument("--window", type=int, default=20, help="movements per probe")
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
    print(
        f"{args.dataset}: {len({s.user_id for s in split.enrol})} users, split={split.strategy}",
        file=sys.stderr,
    )

    naive = LinkageAttack(n_estimators=args.trees, seed=args.seed).fit(split.enrol)
    rows = []
    for name, params in parse_filters(args.filters):
        probe_f = apply_transform(split.probe, name, args.seed, params)
        enrol_f = apply_transform(split.enrol, name, args.seed + 1, params)
        aware = LinkageAttack(n_estimators=args.trees, seed=args.seed).fit(enrol_f)
        r_naive = evaluate_linkage(naive, probe_f, args.window)
        r_aware = evaluate_linkage(aware, probe_f, args.window)
        intent = intent_report(split.probe, probe_f)
        row = {
            "filter": label(name, params),
            "naive_top1": r_naive.top1,
            "naive_eer": r_naive.eer,
            "aware_top1": r_aware.top1,
            "aware_eer": r_aware.eer,
            "chance_top1": r_aware.chance_top1,
            "probes": r_aware.n_probes,
            **{f"intent_{k}": v for k, v in intent.to_dict().items() if k != "sessions"},
        }
        rows.append(row)
        print(
            f"  {row['filter']:32s} naive top1={r_naive.top1:.3f}  aware top1={r_aware.top1:.3f}  "
            f"aware EER={r_aware.eer:.3f}  pre-press err={intent.pre_press_error_px:.1f}px",
            file=sys.stderr,
        )

    args.out.mkdir(parents=True, exist_ok=True)
    stem = args.out / f"compare_{args.dataset}_w{args.window}_seed{args.seed}"
    meta = {
        "experiment": "compare",
        "dataset": args.dataset,
        "split": split.strategy,
        "window_movements": args.window,
        "seed": args.seed,
        "trees": args.trees,
        "commit": _git_commit(),
        "seconds": round(time.time() - started, 1),
    }
    stem.with_suffix(".json").write_text(json.dumps({**meta, "rows": rows}, indent=2))
    stem.with_suffix(".md").write_text(to_markdown(meta, rows))
    print(f"wrote {stem}.json and .md", file=sys.stderr)
    return 0


def to_markdown(meta: dict[str, object], rows: list[dict[str, object]]) -> str:
    head = (
        f"Dataset `{meta['dataset']}`, split `{meta['split']}`, "
        f"{meta['window_movements']} movements per probe, seed {meta['seed']}, "
        f"commit `{meta['commit']}`. Chance top-1 = {rows[0]['chance_top1']:.3f}.\n\n"
        "| Filter | Naive top-1 | Aware top-1 | Aware EER | Presses kept | "
        "Pre-press error (px) | Samples kept |\n| --- | --- | --- | --- | --- | --- | --- |\n"
    )
    body = "".join(
        f"| `{r['filter']}` | {r['naive_top1']:.3f} | {r['aware_top1']:.3f} | "
        f"{r['aware_eer']:.3f} | {r['intent_presses_unchanged']:.0%} | "
        f"{r['intent_pre_press_error_px']:.1f} | {r['intent_samples_ratio']:.0%} |\n"
        for r in rows
    )
    return head + body


if __name__ == "__main__":
    raise SystemExit(main())
