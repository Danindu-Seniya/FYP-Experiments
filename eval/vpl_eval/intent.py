"""Checks that a filter kept the intent analytics depend on.

These are sanity metrics, not the analytics-utility metrics of M3 (heatmaps,
rage and dead clicks, funnel timing). They catch a filter that silently moves
clicks, or moves the point the cursor arrived at just before a click.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

from vpl_eval.schema import Session


@dataclass
class IntentReport:
    sessions: int
    presses_unchanged: float  # share of sessions whose press/release samples are identical
    pre_press_error_px: float  # mean distance of the last move before each press
    pre_press_error_ms: float  # mean time difference of that sample
    samples_ratio: float  # output samples / input samples (bandwidth)

    def to_dict(self) -> dict[str, float | int]:
        return asdict(self)


def _presses(s: Session) -> np.ndarray:
    m = s.kind != "m"
    return np.c_[s.t[m], s.x[m], s.y[m]]


def _pre_press(s: Session) -> np.ndarray:
    """(t, x, y) of the move sample right before each press; NaN row if none."""
    rows = []
    for i in np.flatnonzero(s.kind == "d"):
        j = i - 1
        rows.append([s.t[j], s.x[j], s.y[j]] if j >= 0 and s.kind[j] == "m" else [np.nan] * 3)
    return np.asarray(rows, dtype=float).reshape(-1, 3)


def intent_report(before: list[Session], after: list[Session]) -> IntentReport:
    same, dist, dt = 0, [], []
    n_in = n_out = 0
    for a, b in zip(before, after, strict=True):
        pa, pb = _presses(a), _presses(b)
        same += int(pa.shape == pb.shape and np.allclose(pa, pb))
        qa, qb = _pre_press(a), _pre_press(b)
        if qa.shape == qb.shape and len(qa):
            ok = ~np.isnan(qa[:, 0]) & ~np.isnan(qb[:, 0])
            dist.extend(np.hypot(qa[ok, 1] - qb[ok, 1], qa[ok, 2] - qb[ok, 2]))
            dt.extend(np.abs(qa[ok, 0] - qb[ok, 0]))
        n_in += len(a)
        n_out += len(b)
    return IntentReport(
        sessions=len(before),
        presses_unchanged=same / len(before) if before else float("nan"),
        pre_press_error_px=float(np.mean(dist)) if dist else float("nan"),
        pre_press_error_ms=float(np.mean(dt)) if dt else float("nan"),
        samples_ratio=n_out / n_in if n_in else float("nan"),
    )
