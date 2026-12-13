"""Per-movement kinematic features used by the linkage attacker.

These follow the standard mouse-dynamics feature set (velocity, acceleration,
jerk, curvature and path-efficiency statistics; see Khan et al., 2024, and
Antal et al., 2021). They describe the *signature* of a movement, which is what
the privacy filter tries to remove, so they are the natural first attacker.
"""

from __future__ import annotations

import numpy as np

from vpl_eval.schema import Session
from vpl_eval.segment import Movement, movement_arrays, segment

FEATURE_NAMES: tuple[str, ...] = (
    "duration_ms",
    "n_samples",
    "path_length",
    "straight_distance",
    "straightness",
    "max_deviation_ratio",
    "dir_sin",
    "dir_cos",
    "v_mean",
    "v_std",
    "v_max",
    "time_to_v_max_ratio",
    "a_mean",
    "a_std",
    "a_max",
    "a_min",
    "accel_time_ratio",
    "jerk_mean",
    "jerk_std",
    "turn_mean",
    "turn_std",
    "curvature_mean",
    "curvature_std",
    "sample_dt_mean",
    "sample_dt_std",
    "ends_in_press",
)


def _stats(a: np.ndarray) -> tuple[float, float]:
    return (float(np.mean(a)), float(np.std(a))) if a.size else (0.0, 0.0)


def movement_features(
    t: np.ndarray, x: np.ndarray, y: np.ndarray, ends_in_press: bool
) -> np.ndarray:
    dt = np.maximum(np.diff(t), 1.0)  # ms; loggers repeat timestamps, clamp to 1 ms
    dx, dy = np.diff(x), np.diff(y)
    step = np.hypot(dx, dy)
    path = float(step.sum())
    sx, sy = x[-1] - x[0], y[-1] - y[0]
    straight = float(np.hypot(sx, sy))

    # Largest perpendicular distance from the start-end chord, relative to its length.
    if straight > 0:
        perp = np.abs(sx * (y - y[0]) - sy * (x - x[0])) / straight
        max_dev = float(perp.max()) / straight
    else:
        max_dev = 0.0

    v = step / dt  # px/ms
    t_mid = np.cumsum(dt)
    a = np.diff(v) / dt[1:] if v.size > 1 else np.zeros(0)
    jerk = np.diff(a) / dt[2:] if a.size > 1 else np.zeros(0)

    angle = np.arctan2(dy, dx)
    moving = step > 0
    turn = np.diff(angle[moving])
    turn = (turn + np.pi) % (2 * np.pi) - np.pi
    seg_len = step[moving][1:]
    curvature = turn / np.maximum(seg_len, 1e-6) if turn.size else np.zeros(0)

    v_mean, v_std = _stats(v)
    a_mean, a_std = _stats(a)
    j_mean, j_std = _stats(jerk)
    tr_mean, tr_std = _stats(np.abs(turn))
    c_mean, c_std = _stats(np.abs(curvature))
    dt_mean, dt_std = _stats(dt)
    i_vmax = int(np.argmax(v)) if v.size else 0
    duration = float(t[-1] - t[0])
    direction = np.arctan2(sy, sx)

    feats = [
        duration,
        float(len(t)),
        path,
        straight,
        straight / path if path > 0 else 1.0,
        max_dev,
        float(np.sin(direction)),
        float(np.cos(direction)),
        v_mean,
        v_std,
        float(v.max()) if v.size else 0.0,
        float(t_mid[i_vmax] / duration) if duration > 0 and v.size else 0.0,
        a_mean,
        a_std,
        float(a.max()) if a.size else 0.0,
        float(a.min()) if a.size else 0.0,
        float(np.mean(a > 0)) if a.size else 0.0,
        j_mean,
        j_std,
        tr_mean,
        tr_std,
        c_mean,
        c_std,
        dt_mean,
        dt_std,
        1.0 if ends_in_press else 0.0,
    ]
    return np.nan_to_num(np.asarray(feats, dtype=np.float64), nan=0.0, posinf=0.0, neginf=0.0)


def session_features(session: Session, movements: list[Movement] | None = None) -> np.ndarray:
    """Feature matrix with one row per movement (shape: n_movements x len(FEATURE_NAMES))."""
    movements = segment(session) if movements is None else movements
    if not movements:
        return np.zeros((0, len(FEATURE_NAMES)))
    rows = [movement_features(*movement_arrays(session, m), m.ends_in_press) for m in movements]
    return np.vstack(rows)
