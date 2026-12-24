"""Write a dataset's sessions as vpl wire-format JSONL.

The rrweb plugin's real-data check (packages/rrweb-plugin/scripts/replay-check.mjs)
reads this file, so the plugin can be tested on the same sessions the Python
harness evaluates.

    python -m vpl_eval.experiments.export_jsonl --dataset sapimouse \
        --root ../data/raw/sapimouse --out ../results/sapimouse.jsonl
    python -m vpl_eval.experiments.export_jsonl --dataset synthetic --out ../results/synthetic.jsonl
"""

from __future__ import annotations

import argparse
from pathlib import Path

from vpl_eval.datasets import LOADERS
from vpl_eval.schema import write_jsonl
from vpl_eval.synthetic import make_dataset


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dataset", required=True, choices=["synthetic", *LOADERS])
    parser.add_argument("--root", type=Path, help="raw data folder (real datasets)")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=0, help="synthetic data only")
    args = parser.parse_args(argv)

    if args.dataset == "synthetic":
        sessions = make_dataset(seed=args.seed)
    else:
        if args.root is None:
            parser.error("--root is required for real datasets")
        sessions = LOADERS[args.dataset](args.root)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl(sessions, args.out)
    print(f"wrote {len(sessions)} sessions to {args.out}")


if __name__ == "__main__":
    main()
