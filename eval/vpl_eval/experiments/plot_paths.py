"""Plot the same movements raw and after each filter.

    python -m vpl_eval.experiments.plot_paths --dataset synthetic --out ../docs/figures/paths.png
    python -m vpl_eval.experiments.plot_paths --dataset sapimouse --root ../data/raw/sapimouse

Needs the plots extra: pip install -e ".[plots]".
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from vpl_eval.bridge import REPO_ROOT, apply_transform
from vpl_eval.datasets import LOADERS
from vpl_eval.experiments.compare import label, parse_filters
from vpl_eval.schema import Session
from vpl_eval.segment import segment
from vpl_eval.synthetic import make_dataset

DEFAULT = 'identity,noise,resample,resynth:{"duration":"fitts"}'


def _window(s: Session, n_movements: int) -> Session:
    ms = [m for m in segment(s) if m.ends_in_press][:n_movements]
    if not ms:
        raise ValueError(f"{s.session_id} has no click-ending movements")
    end = ms[-1].end + 1
    return s.slice(0, min(end, len(s)), "#plot")


def main(argv: list[str] | None = None) -> int:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--dataset", default="synthetic", choices=[*LOADERS, "synthetic"])
    p.add_argument("--root", type=Path)
    p.add_argument("--filters", default=DEFAULT)
    p.add_argument("--movements", type=int, default=4)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--out", type=Path, default=REPO_ROOT / "results" / "paths.png")
    args = p.parse_args(argv)

    sessions = (
        make_dataset(n_users=1, sessions_per_user=1, seed=args.seed)
        if args.dataset == "synthetic"
        else LOADERS[args.dataset](args.root)
    )
    src = _window(sessions[0], args.movements)
    filters = parse_filters(args.filters)

    fig, axes = plt.subplots(1, len(filters), figsize=(3.2 * len(filters), 3.4), sharey=True)
    axes = np.atleast_1d(axes)
    for ax, (name, params) in zip(axes, filters, strict=True):
        (s,) = apply_transform([src], name, args.seed, params)
        raw_mv, mv = src.kind == "m", s.kind == "m"
        ax.plot(src.x[raw_mv], src.y[raw_mv], color="#c9c9c9", lw=1, label="raw")
        ax.plot(s.x[mv], s.y[mv], ".-", color="#2b6cb0", lw=0.8, ms=2, label="filtered")
        pr = s.kind == "d"
        ax.scatter(s.x[pr], s.y[pr], color="#d9480f", s=18, zorder=3, label="click")
        ax.set_title(label(name, params), fontsize=9)
        ax.set_aspect("equal")
        ax.tick_params(labelsize=7)
    axes[0].invert_yaxis()  # screen coordinates: y grows downwards (shared by all panels)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, fontsize=8, loc="lower center", ncol=3, frameon=False)
    fig.suptitle(f"Same movements, raw (grey) and filtered (blue): {args.dataset}", fontsize=10)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=150)
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
