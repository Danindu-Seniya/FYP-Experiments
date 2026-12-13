"""Slide figure: privacy, utility and humanness per filter, from evaluate's JSON.

    python -m vpl_eval.experiments.plot_tradeoff ../results/evaluate_sapimouse.json \
        --out ../docs/figures/m4-sapimouse.png

One row per filter, four panels sharing the rows: re-identification by the
filter-aware attacker (lower is better, chance marked), heatmap shift and
time-to-click error (lower is better), and the filter-aware bot detector's AUC
(0.5 = indistinguishable from people). Whiskers are ±1 SD over seeds.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

BASELINE = "#257de0"  # palette slot 1: existing techniques
OURS = "#f47230"  # palette slot 2: re-synthesis
INK = "#1a1a1a"
MUTED = "#6b6b6b"
GRID = "#e6e6e6"


def main(argv: list[str] | None = None) -> int:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("results", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--title", default=None)
    p.add_argument("--floor", type=Path, help="intent_floor JSON: marks the intent-only attacker")
    args = p.parse_args(argv)

    data = json.loads(args.results.read_text())
    rows = data["summary"]
    w = f"w{data['window_movements']}"
    labels = [r["label"] for r in rows]
    colours = [OURS if r["filter"].startswith("resynth") else BASELINE for r in rows]
    ys = list(range(len(rows)))[::-1]

    panels = [
        (f"aware_top1_{w}", "Linked to the right person\n(filter-aware attacker, top-1)", None),
        ("u_heatmap_swd_px", "Heatmap shift (px)", None),
        ("u_time_to_click_error_ms", "Time-to-click error (ms)", None),
        ("aware_detector_auc", "Filter detectable\n(aware detector AUC)", (0.45, 1.02)),
    ]
    fig, axes = plt.subplots(1, len(panels), figsize=(13, 0.42 * len(rows) + 1.6), sharey=True)
    for ax, (key, title, xlim) in zip(axes, panels, strict=True):
        for y, r, c in zip(ys, rows, colours, strict=True):
            v, sd = r[key], r.get(key + "_sd", 0.0)
            ax.errorbar(
                v,
                y,
                xerr=sd,
                fmt="o",
                color=c,
                ms=8,
                mec="white",
                mew=2,
                ecolor=c,
                elinewidth=2,
                capsize=0,
                zorder=3,
            )
        ax.set_title(title, fontsize=10, color=INK, loc="left")
        ax.grid(axis="x", color=GRID, lw=1)
        ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(colors=MUTED, labelsize=9, length=0)
        if xlim:
            ax.set_xlim(*xlim)
        else:
            ax.set_xlim(left=0)
    chance = rows[0]["chance_top1"]
    axes[0].axvline(chance, color=MUTED, lw=1, ls="--", zorder=1)
    axes[0].text(chance, -0.75, f" chance {chance:.3f}", color=MUTED, fontsize=8, va="center")
    axes[0].set_ylim(-1.0, len(rows) - 0.5)
    if args.floor:
        fr = json.loads(args.floor.read_text())["rows"]
        vals = [r["top1"] for r in fr if r["window_movements"] == data["window_movements"]]
        floor = sum(vals) / len(vals)
        axes[0].axvline(floor, color=OURS, lw=1, ls=":", zorder=1)
        axes[0].text(
            floor, -0.35, f" intent only {floor:.3f}", color=MUTED, fontsize=8, va="center"
        )
    axes[3].axvline(0.5, color=MUTED, lw=1, ls="--", zorder=1)
    axes[0].set_yticks(ys, labels, fontsize=9, color=INK)

    from matplotlib.lines import Line2D

    handles = [
        Line2D([], [], marker="o", ls="", color=BASELINE, ms=8, label="existing techniques"),
        Line2D([], [], marker="o", ls="", color=OURS, ms=8, label="re-synthesis (this project)"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=2, frameon=False, fontsize=9)
    title = args.title or (
        f"{data['dataset']}: {data['eval_users']:.0f} people, {len(data['seeds'])} seeds, "
        f"{data['window_movements']}-movement probes. Lower is better in the first three panels."
    )
    fig.suptitle(title, fontsize=11, color=INK, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0.06, 1, 0.97))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=200)
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
