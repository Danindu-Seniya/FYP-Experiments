"""Humanness check: does filtered movement still look human to a bot detector?

Sites use cursor kinematics to catch bots, so a filter that makes people look
like bots would break real sites. The detector here follows the BeCAPTCHA-Mouse
recipe (Acien et al., 2022): it is trained to separate real human movements from
synthetic ones made by the benchmark's function-based method, three path shapes
(linear, quadratic, exponential) x three velocity profiles (constant,
logarithmic, Gaussian), drawn between the same start and end points as the
human movements. Once the staff-signed licence for the real BeCAPTCHA-Mouse
benchmark arrives, its GAN bots can be added as a second detector.

The detector never sees filtered data in training. The reported number is the
share of filtered movements it classifies as human.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
from sklearn.ensemble import RandomForestClassifier

from vpl_eval.features import movement_features
from vpl_eval.schema import Session
from vpl_eval.segment import movement_arrays, segment

SHAPES = ("linear", "quadratic", "exponential")
VELOCITIES = ("constant", "logarithmic", "gaussian")


def function_bot(
    start: np.ndarray,
    end: np.ndarray,
    n: int,
    duration_ms: float,
    rng: np.random.Generator,
    shape: str | None = None,
    velocity: str | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """One BeCAPTCHA-style function-based bot trajectory with n samples."""
    shape = shape or rng.choice(SHAPES)
    velocity = velocity or rng.choice(VELOCITIES)
    n = max(n, 4)
    if velocity == "constant":
        u = np.linspace(0, 1, n)
    elif velocity == "logarithmic":  # distances grow: acceleration
        u = np.linspace(0, 1, n) ** 2
    else:  # Gaussian speed: accelerate then decelerate
        speed = np.exp(-0.5 * ((np.linspace(0, 1, n) - 0.5) / 0.18) ** 2)
        u = np.concatenate([[0], np.cumsum(speed[1:])])
        u = u / u[-1]
    chord = end - start
    dist = float(np.hypot(*chord)) or 1.0
    normal = np.array([-chord[1], chord[0]]) / dist
    a = rng.uniform(-0.3, 0.3)
    if shape == "linear":
        off = np.zeros(n)
    elif shape == "quadratic":
        off = a * dist * 4 * u * (1 - u)
    else:
        k = rng.uniform(1.5, 4.0)
        off = a * dist * (np.exp(k * u) - 1) / (np.exp(k) - 1) * (1 - u) * 4
    pts = start + np.outer(u, chord) + np.outer(off, normal)
    t = np.linspace(0, duration_ms, n)
    return t, np.round(pts[:, 0]), np.round(pts[:, 1])


def _human_movements(sessions: list[Session]):
    for s in sessions:
        for m in segment(s):
            yield (*movement_arrays(s, m), m.ends_in_press)


@dataclass
class HumannessReport:
    movements: int
    human_rate: float  # share of movements classified human

    def to_dict(self) -> dict[str, float | int]:
        return asdict(self)


class BotDetector:
    def __init__(self, seed: int = 0, max_movements: int = 20000):
        self.seed = seed
        self.max_movements = max_movements
        self.model = RandomForestClassifier(
            n_estimators=200, min_samples_leaf=2, n_jobs=-1, random_state=seed
        )

    def fit(self, humans: list[Session]) -> BotDetector:
        rng = np.random.default_rng(self.seed)
        moves = list(_human_movements(humans))
        if len(moves) > self.max_movements:
            idx = rng.choice(len(moves), self.max_movements, replace=False)
            moves = [moves[i] for i in idx]
        X, y = [], []
        for t, x, yy, press in moves:
            X.append(movement_features(t, x, yy, press))
            y.append(1)
            bt, bx, by = function_bot(
                np.array([x[0], yy[0]]), np.array([x[-1], yy[-1]]), len(t), t[-1] - t[0], rng
            )
            X.append(movement_features(bt, bx, by, press))
            y.append(0)
        self.model.fit(np.vstack(X), np.asarray(y))
        return self

    def report(self, sessions: list[Session]) -> HumannessReport:
        X = [movement_features(t, x, y, p) for t, x, y, p in _human_movements(sessions)]
        if not X:
            return HumannessReport(0, float("nan"))
        pred = self.model.predict(np.vstack(X))
        return HumannessReport(len(X), float(np.mean(pred == 1)))

    def bot_report(self, sessions: list[Session], seed: int = 1) -> HumannessReport:
        """Sanity check: fresh function bots on the same endpoints should be caught."""
        rng = np.random.default_rng(seed)
        X = []
        for t, x, y, p in _human_movements(sessions):
            bt, bx, by = function_bot(
                np.array([x[0], y[0]]), np.array([x[-1], y[-1]]), len(t), t[-1] - t[0], rng
            )
            X.append(movement_features(bt, bx, by, p))
        if not X:
            return HumannessReport(0, float("nan"))
        return HumannessReport(len(X), float(np.mean(self.model.predict(np.vstack(X)) == 1)))


def distinguishability_auc(
    train_human: list[Session],
    train_filtered: list[Session],
    test_human: list[Session],
    test_filtered: list[Session],
    seed: int = 0,
    max_movements: int = 20000,
) -> float:
    """ROC AUC of a filter-aware detector that separates raw human movements from
    filtered ones. Trained on one group of people, tested on another.

    0.5 means the filtered paths are indistinguishable from real ones, even to a
    detector built for this filter; 1.0 means they are trivially detectable.
    This is the strong version of the humanness test (cf. "Kinematic features
    are all you need", 2026, which detects generated trajectories almost perfectly).
    """
    from sklearn.metrics import roc_auc_score

    rng = np.random.default_rng(seed)

    def feats(sessions: list[Session]) -> np.ndarray:
        X = [movement_features(t, x, y, p) for t, x, y, p in _human_movements(sessions)]
        X = np.vstack(X) if X else np.zeros((0, 1))
        if len(X) > max_movements:
            X = X[rng.choice(len(X), max_movements, replace=False)]
        return X

    a, b = feats(train_human), feats(train_filtered)
    c, d = feats(test_human), feats(test_filtered)
    if min(len(a), len(b), len(c), len(d)) == 0:
        return float("nan")
    model = RandomForestClassifier(
        n_estimators=200, min_samples_leaf=2, n_jobs=-1, random_state=seed
    )
    model.fit(np.vstack([a, b]), np.r_[np.ones(len(a)), np.zeros(len(b))])
    scores = model.predict_proba(np.vstack([c, d]))[:, 1]
    return float(roc_auc_score(np.r_[np.ones(len(c)), np.zeros(len(d))], scores))
