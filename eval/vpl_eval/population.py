"""Fit the shared pointing model's parameters on held-out people.

The re-synthesis filter draws every movement's bow, velocity-peak shift and
tremor from population-level distributions, and sets durations with Fitts' law.
These are fitted here on people who are *not* in the attack's evaluation set,
so the shared model is never tuned on the people it is tested against.
"""

from __future__ import annotations

import numpy as np

from vpl_eval.schema import Session
from vpl_eval.segment import movement_arrays, segment

FITTS_WIDTH_PX = 32.0
MAX_TREMOR_PX = 2.0


def _robust_sd(values: list[float]) -> float:
    v = np.asarray(values, dtype=float)
    return float(1.4826 * np.median(np.abs(v - np.median(v))))


def fit_population(sessions: list[Session], min_distance_px: float = 30.0) -> dict[str, float]:
    bows, log_w, tremor, mt, ids, dts = [], [], [], [], [], []
    for s in sessions:
        for m in segment(s):
            t, x, y = movement_arrays(s, m)
            dx, dy = x[-1] - x[0], y[-1] - y[0]
            dist = float(np.hypot(dx, dy))
            dur = float(t[-1] - t[0])
            if dist < min_distance_px or dur <= 0 or len(t) < 6:
                continue
            # Signed perpendicular offset from the chord, as a share of the distance.
            perp = (dx * (y - y[0]) - dy * (x - x[0])) / dist
            bows.append(perp[np.argmax(np.abs(perp))] / dist)
            # Velocity-peak time as a share of the duration -> warp exponent.
            v = np.hypot(np.diff(x), np.diff(y)) / np.maximum(np.diff(t), 1.0)
            tp = (t[1:][int(np.argmax(v))] - t[0]) / dur
            tp = float(np.clip(tp, 0.05, 0.95))
            log_w.append(np.log(np.log(0.5) / np.log(tp)))
            # Tremor: spread of the path around a 5-sample moving average.
            if len(x) >= 7:
                k = np.ones(5) / 5
                rx = x[2:-2] - np.convolve(x, k, mode="valid")
                ry = y[2:-2] - np.convolve(y, k, mode="valid")
                tremor.append(_robust_sd(list(np.r_[rx, ry])))
            mt.append(dur)
            ids.append(np.log2(dist / FITTS_WIDTH_PX + 1))
            dts.extend(np.diff(t))
    if len(mt) < 20:
        raise ValueError(f"only {len(mt)} usable movements; need at least 20 to fit the model")
    b, a = np.polyfit(np.asarray(ids), np.asarray(mt), 1)
    # Robust spreads (MAD x 1.4826): real logs contain overshoots, corrections and
    # mis-segmented movements whose extreme values would inflate a plain std.
    return {
        "bowSd": _robust_sd(bows),
        "skewMean": float(np.median(log_w)),
        "skewSd": _robust_sd(log_w),
        # Capped: at coarse sampling rates the residual measures curvature, not tremor.
        "tremorPx": float(min(np.median(tremor), MAX_TREMOR_PX)) if tremor else 0.6,
        "fittsA": float(max(a, 0.0)),
        "fittsB": float(max(b, 1.0)),
        "fittsWidthPx": FITTS_WIDTH_PX,
        "intervalMs": float(np.median(dts)),
        "_movements": float(len(mt)),
    }
