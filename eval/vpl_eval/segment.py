"""Movement segmentation, with the same rules as packages/core/src/segment.ts.

A movement is a run of move samples that ends at a button press or at a pause of
at least ``pause_ms``. Runs with fewer than ``min_samples`` move samples are dropped.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from vpl_eval.schema import Session

DEFAULT_PAUSE_MS = 300.0
DEFAULT_MIN_SAMPLES = 4


@dataclass(frozen=True)
class Movement:
    start: int
    end: int  # exclusive
    ends_in_press: bool


def segment(
    session: Session,
    pause_ms: float = DEFAULT_PAUSE_MS,
    min_samples: int = DEFAULT_MIN_SAMPLES,
) -> list[Movement]:
    out: list[Movement] = []
    run_start = -1

    def close(end: int, press: bool) -> None:
        nonlocal run_start
        if run_start >= 0 and end - run_start >= min_samples:
            out.append(Movement(run_start, end, press))
        run_start = -1

    t, kind = session.t, session.kind
    for i in range(len(session)):
        if kind[i] != "m":
            close(i, kind[i] == "d")
            continue
        if run_start >= 0 and t[i] - t[i - 1] >= pause_ms:
            close(i, False)
        if run_start < 0:
            run_start = i
    close(len(session), False)
    return out


def movement_arrays(session: Session, m: Movement) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    return session.t[m.start : m.end], session.x[m.start : m.end], session.y[m.start : m.end]
