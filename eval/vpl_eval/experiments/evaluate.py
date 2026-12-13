"""M4 evaluation: privacy, analytics utility and humanness for every filter.

    python -m vpl_eval.experiments.evaluate --dataset sapimouse --root ../data/raw/sapimouse
    python -m vpl_eval.experiments.evaluate --dataset balabit --root ../data/raw/balabit \
        --seeds 0,1,2

Protocol, per seed:
1. Split *people* into a population group (30%) and an evaluation group (70%).
2. Fit the shared pointing model (resynth parameters) and train the bot
   detector on the population group only.
3. On the evaluation group, enrol on earlier sessions and probe with later ones.
4. For each filter, filter enrolment and probes, then report
   * privacy: naive and filter-aware linkage (top-1, EER) for 20-movement probes
     and whole sessions;
   * utility: heatmap distance, clicks unchanged, time-to-click error, path length;
   * humanness: share of filtered movements a BeCAPTCHA-style bot detector calls
     human, and the ROC AUC of a filter-aware detector trained to tell filtered
     from real movements (0.5 = indistinguishable).

A filter spec is NAME or NAME:{json}. In the JSON, "$population": true merges the
parameters fitted in step 2.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from vpl_eval.attacks import LinkageAttack, evaluate_linkage, probe_log_proba
from vpl_eval.bridge import REPO_ROOT, apply_transform
from vpl_eval.datasets import LOADERS
from vpl_eval.experiments.compare import parse_filters
from vpl_eval.experiments.linkage import _git_commit
from vpl_eval.humanness import BotDetector, distinguishability_auc
from vpl_eval.population import fit_population
from vpl_eval.splits import split_sessions, split_users
from vpl_eval.synthetic import make_dataset
from vpl_eval.utility import utility_report

DEFAULT_FILTERS = ",".join(
    [
        "identity",
        "throttle",
        "coarsen",
        "resample",
        'noise:{"sigmaPx":5,"sigmaMs":5}',
        'noise:{"sigmaPx":20,"sigmaMs":20}',
        'resynth:{"duration":"quantise"}',
        'resynth:{"duration":"fitts"}',
        'resynth:{"duration":"quantise","$population":true}',
        'resynth:{"duration":"fitts","$population":true}',
    ]
)

LABELS = {
    "identity": "raw (no filter)",
    "throttle": "rrweb throttle 50 ms",
    "coarsen": "coarsen 50 ms / 8 px",
    "resample": "resample 50 ms",
    'noise:{"sigmaPx":5,"sigmaMs":5}': "noise 5 px / 5 ms",
    'noise:{"sigmaPx":20,"sigmaMs":20}': "noise 20 px / 20 ms",
    'resynth:{"duration":"quantise"}': "resynth, quantised, default model",
    'resynth:{"duration":"fitts"}': "resynth, Fitts, default model",
    'resynth:{"duration":"quantise","$population":true}': "resynth, quantised, fitted model",
    'resynth:{"duration":"fitts","$population":true}': "resynth, Fitts, fitted model",
}


def _spec(name: str, params: dict[str, object]) -> str:
    return name + (":" + json.dumps(params, separators=(",", ":")) if params else "")


def run_seed(
    sessions, filters, seed: int, trees: int, window: int
) -> tuple[list[dict], dict[str, float], dict[str, float]]:
    pop, ev = split_users(sessions, 0.3, seed)
    enrol_like = [s for s in pop if s.meta.get("split", "enrol") == "enrol"]
    fitted = fit_population(enrol_like)
    model = {k: v for k, v in fitted.items() if not k.startswith("_")}
    detector = BotDetector(seed=seed).fit(pop)

    split = split_sessions(ev)
    naive = LinkageAttack(n_estimators=trees, seed=seed).fit(split.enrol)
    sanity = {
        "detector_human_rate_on_raw_eval": detector.report(split.probe).human_rate,
        "detector_human_rate_on_fresh_bots": detector.bot_report(split.probe, seed).human_rate,
        "eval_users": float(len({s.user_id for s in split.enrol})),
        "population_users": float(len({s.user_id for s in pop})),
    }

    rows = []
    for name, params in filters:
        spec = _spec(name, params)
        p = dict(params)
        if p.pop("$population", False):
            p = {**model, **p}
        t0 = time.time()
        probe_f = apply_transform(split.probe, name, seed, p)
        enrol_f = apply_transform(split.enrol, name, seed + 1000, p)
        aware = LinkageAttack(n_estimators=trees, seed=seed).fit(enrol_f)
        lp_naive = probe_log_proba(naive, probe_f)
        lp_aware = probe_log_proba(aware, probe_f)
        row = {"filter": spec, "label": LABELS.get(spec, spec), "seed": seed}
        for tag, attack, lp in (("naive", naive, lp_naive), ("aware", aware, lp_aware)):
            for k, key in ((window, f"w{window}"), (None, "all")):
                r = evaluate_linkage(attack, probe_f, k, lp)
                row[f"{tag}_top1_{key}"] = r.top1
                row[f"{tag}_eer_{key}"] = r.eer
        row["chance_top1"] = r.chance_top1
        row.update({f"u_{k}": v for k, v in utility_report(split.probe, probe_f).to_dict().items()})
        row["human_rate"] = detector.report(probe_f).human_rate
        pop_f = apply_transform(pop, name, seed + 2000, p)
        row["aware_detector_auc"] = (
            0.5
            if name == "identity"
            else distinguishability_auc(pop, pop_f, split.probe, probe_f, seed)
        )
        rows.append(row)
        aware_w = row[f"aware_top1_w{window}"]
        print(
            f"  seed {seed} {row['label']:36s} aware top1 w{window}={aware_w:.3f} "
            f"all={row['aware_top1_all']:.3f}  SWD={row['u_heatmap_swd_px']:.1f}px  "
            f"TTC err={row['u_time_to_click_error_ms']:.0f}ms  human={row['human_rate']:.2f}  "
            f"aware-det AUC={row['aware_detector_auc']:.2f}  ({time.time() - t0:.0f}s)",
            file=sys.stderr,
        )
    return rows, fitted, sanity


def summarise(rows: list[dict]) -> list[dict]:
    import numpy as np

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
        f"Dataset `{meta['dataset']}`, {meta['eval_users']:.0f} people in the evaluation group, "
        f"{len(meta['seeds'])} seed(s), {window}-movement probes, commit `{meta['commit']}`. "
        f"Chance top-1 = {summary[0]['chance_top1']:.3f}. Mean ± SD over seeds.",
        "",
        "| Filter | Naive top-1 | Aware top-1 | Aware top-1 (whole session) | Aware EER | "
        "Heatmap shift (px) | Clicks kept | Time-to-click error (ms) | Judged human | "
        "Aware detector AUC |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    w = f"w{window}"
    for s in summary:

        def f(k: str, d: int = 3, s: dict = s) -> str:
            return f"{s[k]:.{d}f} ± {s[k + '_sd']:.{d}f}"

        lines.append(
            f"| {s['label']} | {f(f'naive_top1_{w}')} | {f(f'aware_top1_{w}')} | "
            f"{f('aware_top1_all')} | {f(f'aware_eer_{w}')} | {s['u_heatmap_swd_px']:.1f} | "
            f"{s['u_clicks_unchanged']:.0%} | {s['u_time_to_click_error_ms']:.0f} | "
            f"{s['human_rate']:.2f} | {s['aware_detector_auc']:.2f} |"
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--dataset", required=True, choices=[*LOADERS, "synthetic"])
    p.add_argument("--root", type=Path)
    p.add_argument("--filters", default=DEFAULT_FILTERS)
    p.add_argument("--seeds", default="0")
    p.add_argument("--window", type=int, default=20)
    p.add_argument("--trees", type=int, default=200)
    p.add_argument("--out", type=Path, default=REPO_ROOT / "results")
    args = p.parse_args(argv)

    started = time.time()
    if args.dataset == "synthetic":
        sessions = make_dataset(n_users=30, seed=0)
    else:
        if args.root is None:
            p.error("--root is required for real datasets")
        sessions = LOADERS[args.dataset](args.root)
    filters = parse_filters(args.filters)
    seeds = [int(s) for s in args.seeds.split(",")]

    rows, fitted_models, sanity_all = [], {}, {}
    for seed in seeds:
        r, fitted, sanity = run_seed(sessions, filters, seed, args.trees, args.window)
        rows.extend(r)
        fitted_models[str(seed)] = fitted
        sanity_all[str(seed)] = sanity
        print(f"  seed {seed} fitted model: {fitted}", file=sys.stderr)
        print(f"  seed {seed} detector sanity: {sanity}", file=sys.stderr)

    summary = summarise(rows)
    meta = {
        "experiment": "evaluate",
        "dataset": args.dataset,
        "seeds": seeds,
        "window_movements": args.window,
        "trees": args.trees,
        "commit": _git_commit(),
        "seconds": round(time.time() - started, 1),
        "eval_users": next(iter(sanity_all.values()))["eval_users"],
        "fitted_models": fitted_models,
        "sanity": sanity_all,
    }
    args.out.mkdir(parents=True, exist_ok=True)
    stem = args.out / f"evaluate_{args.dataset}"
    stem.with_suffix(".json").write_text(
        json.dumps({**meta, "summary": summary, "rows": rows}, indent=2)
    )
    stem.with_suffix(".md").write_text(to_markdown(meta, summary, args.window))
    print(f"wrote {stem}.json and .md ({meta['seconds']}s)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
