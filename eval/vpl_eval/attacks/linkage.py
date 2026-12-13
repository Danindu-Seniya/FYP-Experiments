"""Cross-session linkage attack.

The attacker holds labelled enrolment sessions (one pseudonymous id per person)
and receives an unlabelled probe: a window of K consecutive movements from a
different session. It ranks every enrolled person by how likely they produced
the probe. This is the replay vendor's question, "which known visitor is this?".

Model: a random forest on per-movement kinematic features; a probe's score for a
person is the mean log-probability of its movements. Two conditions are run:

* naive: trained on raw enrolment data, tested on filtered probes.
* aware: trained on enrolment data passed through the same filter, so it knows
  the defence (Hanisch et al., PoPETs 2024).

With the identity filter both conditions equal the raw baseline.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_curve

from vpl_eval.features import FEATURE_NAMES, session_features
from vpl_eval.schema import Session


@dataclass
class LinkageResult:
    window_movements: int | None  # None = the whole probe session
    n_users: int
    n_probes: int
    top1: float
    top5: float
    mean_rank: float
    eer: float
    chance_top1: float

    def to_dict(self) -> dict[str, float | int | None]:
        return asdict(self)


class LinkageAttack:
    def __init__(self, n_estimators: int = 300, max_movements_per_user: int = 3000, seed: int = 0):
        self.max_movements_per_user = max_movements_per_user
        self.seed = seed
        self.model = RandomForestClassifier(
            n_estimators=n_estimators,
            class_weight="balanced",
            min_samples_leaf=2,
            n_jobs=-1,
            random_state=seed,
        )
        self.users_: np.ndarray | None = None

    def fit(self, enrol: list[Session]) -> LinkageAttack:
        rng = np.random.default_rng(self.seed)
        xs, ys = [], []
        by_user: dict[str, list[np.ndarray]] = {}
        for s in enrol:
            f = session_features(s)
            if len(f):
                by_user.setdefault(s.user_id, []).append(f)
        for user, mats in by_user.items():
            f = np.vstack(mats)
            if len(f) > self.max_movements_per_user:
                f = f[rng.choice(len(f), self.max_movements_per_user, replace=False)]
            xs.append(f)
            ys.extend([user] * len(f))
        if not xs:
            raise ValueError("no movements in enrolment data")
        self.model.fit(np.vstack(xs), np.asarray(ys))
        self.users_ = self.model.classes_
        return self

    def score(self, features: np.ndarray) -> np.ndarray:
        """Score per enrolled user (higher = more likely) for one probe's movement features."""
        proba = np.clip(self.model.predict_proba(features), 1e-6, 1.0)
        return np.log(proba).mean(axis=0)


def _windows(features: np.ndarray, k: int | None) -> list[np.ndarray]:
    if k is None:
        return [features] if len(features) else []
    return [features[i : i + k] for i in range(0, len(features) - k + 1, k)]


def _eer(genuine: np.ndarray, impostor: np.ndarray) -> float:
    y = np.r_[np.ones(len(genuine)), np.zeros(len(impostor))]
    fpr, tpr, _ = roc_curve(y, np.r_[genuine, impostor])
    fnr = 1 - tpr
    i = int(np.nanargmin(np.abs(fnr - fpr)))
    return float((fpr[i] + fnr[i]) / 2)


def evaluate_linkage(
    attack: LinkageAttack, probes: list[Session], window_movements: int | None
) -> LinkageResult:
    assert attack.users_ is not None, "fit the attack first"
    users = attack.users_
    index = {u: i for i, u in enumerate(users)}
    ranks, genuine, impostor = [], [], []
    for s in probes:
        if s.user_id not in index:
            continue
        for w in _windows(session_features(s), window_movements):
            scores = attack.score(w)
            true = index[s.user_id]
            # Rank 1 = best. Ties count against the attacker.
            ranks.append(int(np.sum(scores >= scores[true])))
            genuine.append(scores[true])
            impostor.extend(np.delete(scores, true))
    ranks_a = np.asarray(ranks)
    n = len(ranks_a)
    return LinkageResult(
        window_movements=window_movements,
        n_users=len(users),
        n_probes=n,
        top1=float(np.mean(ranks_a == 1)) if n else float("nan"),
        top5=float(np.mean(ranks_a <= 5)) if n else float("nan"),
        mean_rank=float(ranks_a.mean()) if n else float("nan"),
        eer=_eer(np.asarray(genuine), np.asarray(impostor)) if n else float("nan"),
        chance_top1=1.0 / len(users),
    )


__all__ = ["FEATURE_NAMES", "LinkageAttack", "LinkageResult", "evaluate_linkage"]
