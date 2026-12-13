import numpy as np
import pytest

from vpl_eval.humanness import BotDetector, function_bot
from vpl_eval.population import fit_population
from vpl_eval.splits import split_users
from vpl_eval.synthetic import make_dataset
from vpl_eval.utility import heatmap_overlap, sliced_wasserstein, utility_report


def test_sliced_wasserstein_is_zero_for_same_cloud_and_grows_with_shift():
    rng = np.random.default_rng(0)
    a = rng.uniform(0, 500, size=(300, 2))
    assert sliced_wasserstein(a, a) == pytest.approx(0.0)
    near = sliced_wasserstein(a, a + [5, 0])
    far = sliced_wasserstein(a, a + [50, 0])
    assert 0 < near < far
    # A pure shift of d px along x projects to |d cos(theta)|, mean 2d/pi.
    assert far == pytest.approx(50 * 2 / np.pi, rel=0.15)


def test_heatmap_overlap_bounds():
    a = np.array([[10.0, 10.0], [40.0, 40.0]])
    assert heatmap_overlap(a, a) == pytest.approx(1.0)
    assert heatmap_overlap(a, a + 1000) == pytest.approx(0.0)


def test_utility_of_identity_is_perfect():
    s = make_dataset(n_users=2, sessions_per_user=1, n_movements=10)
    r = utility_report(s, s)
    assert r.heatmap_swd_px == pytest.approx(0.0)
    assert r.clicks_unchanged == 1.0
    assert r.time_to_click_error_ms == 0.0
    assert r.path_length_ratio == pytest.approx(1.0)


def test_function_bot_keeps_endpoints_and_length():
    rng = np.random.default_rng(1)
    for shape in ("linear", "quadratic", "exponential"):
        for vel in ("constant", "logarithmic", "gaussian"):
            t, x, y = function_bot(np.array([0, 0]), np.array([300, 100]), 30, 600, rng, shape, vel)
            assert len(t) == 30 and t[-1] == 600
            assert (x[0], y[0]) == (0, 0) and (x[-1], y[-1]) == (300, 100)


def test_bot_detector_separates_function_bots_from_people():
    data = make_dataset(n_users=6, sessions_per_user=2, n_movements=30, seed=3)
    train, test = split_users(data, 0.5, seed=0)
    det = BotDetector(seed=0).fit(train)
    assert det.report(test).human_rate > 0.9
    assert det.bot_report(test).human_rate < 0.1


def test_split_users_is_disjoint_and_deterministic():
    data = make_dataset(n_users=10, sessions_per_user=2, n_movements=5)
    a, b = split_users(data, 0.3, seed=4)
    assert {s.user_id for s in a}.isdisjoint({s.user_id for s in b})
    assert len({s.user_id for s in a}) == 3
    assert [s.session_id for s in split_users(data, 0.3, seed=4)[0]] == [s.session_id for s in a]


def test_fit_population_returns_resynth_parameters():
    params = fit_population(make_dataset(n_users=4, sessions_per_user=1, n_movements=30))
    for key in ("bowSd", "skewMean", "skewSd", "tremorPx", "fittsA", "fittsB", "intervalMs"):
        assert np.isfinite(params[key])
    assert params["fittsB"] > 0


def test_fit_population_needs_enough_movements():
    with pytest.raises(ValueError, match="usable movements"):
        fit_population(make_dataset(n_users=1, sessions_per_user=1, n_movements=3))
