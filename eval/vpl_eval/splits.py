"""Enrolment / probe splits for linkage experiments.

A split never puts two pieces of the same session on both sides unless the
dataset has only one session per person (strategy "time"), and that case is
reported in the results so it is not mistaken for cross-session linkage.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

import numpy as np

from vpl_eval.schema import Session

STRATEGIES = ("auto", "meta", "last-session", "time")


@dataclass
class Split:
    enrol: list[Session]
    probe: list[Session]
    strategy: str


def split_sessions(
    sessions: list[Session], strategy: str = "auto", enrol_share: float = 0.7
) -> Split:
    if strategy not in STRATEGIES:
        raise ValueError(f"unknown split strategy {strategy}; choose from {STRATEGIES}")
    if strategy == "auto":
        if sessions and all(s.meta.get("split") in ("enrol", "probe") for s in sessions):
            strategy = "meta"
        else:
            per_user: dict[str, int] = defaultdict(int)
            for s in sessions:
                per_user[s.user_id] += 1
            strategy = "last-session" if min(per_user.values(), default=0) >= 2 else "time"

    if strategy == "meta":
        enrol = [s for s in sessions if s.meta.get("split") == "enrol"]
        probe = [s for s in sessions if s.meta.get("split") == "probe"]
    elif strategy == "last-session":
        by_user: dict[str, list[Session]] = defaultdict(list)
        for s in sessions:
            by_user[s.user_id].append(s)
        enrol, probe = [], []
        for user_sessions in by_user.values():
            ordered = sorted(user_sessions, key=lambda s: s.session_id)
            if len(ordered) < 2:
                continue
            enrol.extend(ordered[:-1])
            probe.append(ordered[-1])
    else:  # time
        enrol, probe = [], []
        for s in sessions:
            cut = int(len(s) * enrol_share)
            enrol.append(s.slice(0, cut, "#enrol"))
            probe.append(s.slice(cut, len(s), "#probe"))

    users = {s.user_id for s in enrol} & {s.user_id for s in probe}
    return Split(
        enrol=[s for s in enrol if s.user_id in users],
        probe=[s for s in probe if s.user_id in users],
        strategy=strategy,
    )


def split_users(
    sessions: list[Session], population_share: float = 0.3, seed: int = 0
) -> tuple[list[Session], list[Session]]:
    """Split people (not sessions) into a population group, used only to fit the
    shared model and the bot detector, and an evaluation group for the attack."""
    users = sorted({s.user_id for s in sessions})
    rng = np.random.default_rng(seed)
    rng.shuffle(users)
    k = max(1, int(round(len(users) * population_share)))
    pop = set(users[:k])
    return [s for s in sessions if s.user_id in pop], [s for s in sessions if s.user_id not in pop]
