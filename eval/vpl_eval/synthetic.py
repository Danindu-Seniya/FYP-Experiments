"""Synthetic users for tests and CI smoke runs only.

Each synthetic user has their own motor parameters (speed, overshoot, curvature,
tremor, sampling jitter). Paths follow a minimum-jerk profile plus those personal
deviations. Results on synthetic data are never reported as findings; they only
check that the pipeline works end to end without downloading a dataset.
"""

from __future__ import annotations

import numpy as np

from vpl_eval.schema import Session


def _min_jerk(tau: np.ndarray) -> np.ndarray:
    return 10 * tau**3 - 15 * tau**4 + 6 * tau**5


def make_user_params(rng: np.random.Generator) -> dict[str, float]:
    return {
        "speed": rng.uniform(0.6, 1.6),  # px/ms peak scale
        "curve": rng.uniform(-0.25, 0.25),  # lateral bow as a share of distance
        "overshoot": rng.uniform(0.0, 0.12),
        "tremor": rng.uniform(0.2, 2.0),  # px
        "dt": rng.uniform(8.0, 20.0),  # ms between samples
        "pause": rng.uniform(150.0, 900.0),  # ms dwell before click
    }


def make_session(
    user_id: str,
    session_id: str,
    params: dict[str, float],
    rng: np.random.Generator,
    n_movements: int = 40,
    screen: tuple[int, int] = (1920, 1080),
) -> Session:
    ts, xs, ys, ks = [], [], [], []
    t = 0.0
    pos = np.array([screen[0] / 2, screen[1] / 2])
    for _ in range(n_movements):
        target = np.array([rng.uniform(20, screen[0] - 20), rng.uniform(20, screen[1] - 20)])
        vec = target - pos
        dist = float(np.hypot(*vec)) + 1e-6
        duration = 150 + dist / params["speed"] * rng.uniform(0.85, 1.15)
        n = max(int(duration / params["dt"]), 5)
        tau = np.linspace(0, 1, n)
        s = _min_jerk(tau) * (1 + params["overshoot"] * np.sin(np.pi * tau) ** 2 * (tau > 0.6))
        normal = np.array([-vec[1], vec[0]]) / dist
        bow = params["curve"] * dist * np.sin(np.pi * tau)
        path = pos + np.outer(s, vec) + np.outer(bow, normal)
        path += rng.normal(0, params["tremor"], size=path.shape)
        path[-1] = target
        times = t + np.cumsum(rng.normal(params["dt"], params["dt"] * 0.15, size=n).clip(1))
        ts.extend(times)
        xs.extend(path[:, 0])
        ys.extend(path[:, 1])
        ks.extend(["m"] * n)
        t = float(times[-1]) + params["pause"] * rng.uniform(0.7, 1.3)
        ts.extend([t, t + rng.uniform(60, 140)])
        xs.extend([target[0]] * 2)
        ys.extend([target[1]] * 2)
        ks.extend(["d", "u"])
        t = ts[-1] + rng.uniform(100, 600)
        pos = target
    return Session(
        session_id=session_id,
        user_id=user_id,
        t=np.asarray(ts),
        x=np.asarray(xs),
        y=np.asarray(ys),
        kind=np.asarray(ks, dtype="<U1"),
        dataset="synthetic",
    )


def make_dataset(
    n_users: int = 20, sessions_per_user: int = 3, seed: int = 0, n_movements: int = 40
) -> list[Session]:
    rng = np.random.default_rng(seed)
    out = []
    for u in range(n_users):
        params = make_user_params(rng)
        for s in range(sessions_per_user):
            out.append(
                make_session(f"synthetic-{u}", f"synthetic-{u}/s{s}", params, rng, n_movements)
            )
    return out
