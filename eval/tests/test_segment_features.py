import numpy as np

from vpl_eval.features import FEATURE_NAMES, movement_features, session_features
from vpl_eval.schema import Session
from vpl_eval.segment import Movement, segment


def make(samples):
    t, x, y, k = zip(*samples, strict=True)
    return Session(
        "s", "u", np.array(t, float), np.array(x, float), np.array(y, float), np.array(k)
    )


def moves(t0, n, dt=16):
    return [(t0 + i * dt, i * 5, i * 2, "m") for i in range(n)]


# These cases mirror packages/core/test/segment.test.ts so both sides agree.
def test_press_ends_movement():
    s = make([*moves(0, 6), (100, 30, 12, "d"), (180, 30, 12, "u")])
    assert segment(s) == [Movement(0, 6, True)]


def test_pause_splits():
    s = make([*moves(0, 5), *moves(1000, 5)])
    assert segment(s) == [Movement(0, 5, False), Movement(5, 10, False)]


def test_short_runs_dropped():
    s = make([*moves(0, 2), (40, 0, 0, "d"), *moves(50, 6)])
    assert segment(s) == [Movement(3, 9, False)]


def test_features_of_a_straight_line():
    t = np.arange(0, 100, 10, dtype=float)
    x = t * 2
    y = np.zeros_like(t)
    f = dict(zip(FEATURE_NAMES, movement_features(t, x, y, True), strict=True))
    assert f["straightness"] == 1.0
    assert f["max_deviation_ratio"] == 0.0
    assert f["v_mean"] == 2.0
    assert f["dir_cos"] == 1.0
    assert f["ends_in_press"] == 1.0


def test_features_are_finite_with_repeated_points():
    t = np.array([0, 0, 0, 10, 20], float)
    x = np.array([5, 5, 5, 5, 6], float)
    f = movement_features(t, x, x.copy(), False)
    assert np.all(np.isfinite(f))


def test_session_features_shape():
    s = make([*moves(0, 6), (100, 30, 12, "d"), *moves(1000, 8)])
    assert session_features(s).shape == (2, len(FEATURE_NAMES))
