"""Audit: how linkable are the cursor paths in a site's own rrweb recordings?

Session-replay vendors and site owners can run this on recordings they already
hold, before and after turning the privacy plugin on. It trains the same
linkage attacker as the experiments on each person's earlier sessions and asks
it to pick the person behind each later session, then repeats that with the
attacker retrained on filtered data (the filter-aware attacker).

    python -m vpl_eval.audit --root recordings/ [--filter SPEC] [--out audit.md]

``recordings/`` holds one folder per person (a pseudonymous id) with one rrweb
JSON file per session; see vpl_eval/datasets/rrweb.py. Only cursor events are
read. Use ``--dataset sapimouse`` (or another loader) to audit a research set.

Read the result as risk, not proof: a small site with few people per probe has
a high chance rate, and one attacker family gives a lower bound on what a
determined attacker can do.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from vpl_eval.attacks import LinkageAttack, evaluate_linkage, probe_log_proba
from vpl_eval.bridge import apply_transform
from vpl_eval.datasets import LOADERS
from vpl_eval.experiments.compare import parse_filters
from vpl_eval.schema import Session
from vpl_eval.segment import segment
from vpl_eval.splits import split_sessions

MIN_PEOPLE = 3
# The rrweb plugin's default setting (packages/rrweb-plugin/src/privacy.ts).
PLUGIN_DEFAULT = 'resynth:{"duration":"quantise","intervalMs":50,"intervalJitterMs":2}'


@dataclass
class AuditRow:
    stage: str
    probes_whole: int
    top1_whole: float
    top1_window: float | None
    eer_window: float | None
    chance_top1: float


@dataclass
class AuditReport:
    people: int
    sessions: int
    movements: int
    split: str
    window_movements: int
    filter: str
    rows: list[AuditRow]

    def verdict(self) -> str:
        raw, filt = self.rows[0], self.rows[-1]

        def times(r: AuditRow) -> float:
            return r.top1_whole / r.chance_top1 if r.chance_top1 else float("nan")

        return (
            f"Raw cursor data links {raw.top1_whole:.0%} of sessions to the right person "
            f"({times(raw):.1f} times chance). With `{self.filter}` and an attacker that "
            f"knows it, {filt.top1_whole:.0%} ({times(filt):.1f} times chance)."
        )

    def to_markdown(self) -> str:
        lines = [
            "# Cursor re-identification audit",
            "",
            f"{self.people} people, {self.sessions} sessions, {self.movements} movements. "
            f"Split: {self.split}.",
            "",
            self.verdict(),
            "",
            f"| Stage | Whole sessions linked | {self.window_movements}-movement windows linked "
            f"| EER ({self.window_movements} moves) | Chance |",
            "| --- | --- | --- | --- | --- |",
        ]
        for r in self.rows:
            w = "n/a" if r.top1_window is None else f"{r.top1_window:.1%}"
            e = "n/a" if r.eer_window is None else f"{r.eer_window:.3f}"
            lines.append(
                f"| {r.stage} | {r.top1_whole:.1%} ({r.probes_whole}) | {w} | {e} | "
                f"{r.chance_top1:.1%} |"
            )
        if self.split == "time":
            lines += [
                "",
                "Each person had only one session, so the audit split sessions in time. "
                "That measures linkage within a visit, which is easier than across visits.",
            ]
        return "\n".join(lines) + "\n"


def _stage(attack: LinkageAttack, probes: list[Session], window: int, stage: str) -> AuditRow:
    lp = probe_log_proba(attack, probes)
    whole = evaluate_linkage(attack, probes, None, lp)
    win = evaluate_linkage(attack, probes, window, lp)
    has_windows = win.n_probes > 0
    return AuditRow(
        stage=stage,
        probes_whole=whole.n_probes,
        top1_whole=whole.top1,
        top1_window=win.top1 if has_windows else None,
        eer_window=win.eer if has_windows else None,
        chance_top1=whole.chance_top1,
    )


def run_audit(
    sessions: list[Session],
    filter_spec: str = PLUGIN_DEFAULT,
    window: int = 20,
    trees: int = 200,
    seed: int = 0,
) -> AuditReport:
    people = {s.user_id for s in sessions}
    if len(people) < MIN_PEOPLE:
        raise ValueError(f"need sessions from at least {MIN_PEOPLE} people, got {len(people)}")
    split = split_sessions(sessions)
    ((name, params),) = parse_filters(filter_spec)

    raw_attack = LinkageAttack(n_estimators=trees, seed=seed).fit(split.enrol)
    rows = [_stage(raw_attack, split.probe, window, "raw")]
    probe_f = apply_transform(split.probe, name, seed, params)
    enrol_f = apply_transform(split.enrol, name, seed + 1000, params)
    aware = LinkageAttack(n_estimators=trees, seed=seed).fit(enrol_f)
    rows.append(_stage(aware, probe_f, window, "filtered, filter-aware attacker"))
    return AuditReport(
        people=len({s.user_id for s in split.enrol}),
        sessions=len(sessions),
        movements=sum(len(segment(s)) for s in sessions),
        split=split.strategy,
        window_movements=window,
        filter=filter_spec,
        rows=rows,
    )


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--dataset", default="rrweb", choices=list(LOADERS))
    p.add_argument(
        "--filter", default=PLUGIN_DEFAULT, help="filter spec (default: the plugin's setting)"
    )
    p.add_argument("--window", type=int, default=20)
    p.add_argument("--trees", type=int, default=200)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--out", type=Path, help="write the report as Markdown, plus a .json beside it")
    args = p.parse_args(argv)

    report = run_audit(
        LOADERS[args.dataset](args.root), args.filter, args.window, args.trees, args.seed
    )
    md = report.to_markdown()
    print(md)
    if args.out:
        args.out.write_text(md)
        args.out.with_suffix(".json").write_text(json.dumps(asdict(report), indent=2))
        print(f"wrote {args.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
