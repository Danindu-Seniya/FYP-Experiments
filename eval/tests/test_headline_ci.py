import numpy as np

from vpl_eval.experiments.headline_ci import cluster_bootstrap


def test_cluster_bootstrap_resamples_people_and_brackets_the_mean():
    # Filter a: person p1 always linked, p2 never. Filter b: nobody linked.
    hits = {"a": {"p1": [1] * 10, "p2": [0] * 10}, "b": {"p1": [0] * 10, "p2": [0] * 10}}
    boot = cluster_bootstrap(hits, ["a", "b"], n_boot=2000, seed=0)
    # Whole people come along, so a's top-1 can only be 0, 0.5 or 1.
    assert set(np.unique(boot[:, 0])) <= {0.0, 0.5, 1.0}
    assert abs(boot[:, 0].mean() - 0.5) < 0.05
    assert (boot[:, 1] == 0).all()
