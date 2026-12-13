import json

from vpl_eval.attacks import LinkageAttack, evaluate_linkage
from vpl_eval.experiments.linkage import main
from vpl_eval.splits import split_sessions
from vpl_eval.synthetic import make_dataset


def test_attack_beats_chance_on_synthetic_users():
    split = split_sessions(make_dataset(n_users=8, sessions_per_user=2, n_movements=25, seed=1))
    assert split.strategy == "last-session"
    attack = LinkageAttack(n_estimators=50, seed=0).fit(split.enrol)
    r = evaluate_linkage(attack, split.probe, window_movements=10)
    assert r.n_users == 8
    assert r.top1 > 3 * r.chance_top1


def test_time_split_used_when_one_session_per_user():
    split = split_sessions(make_dataset(n_users=3, sessions_per_user=1, n_movements=10))
    assert split.strategy == "time"
    assert len(split.enrol) == len(split.probe) == 3


def test_experiment_cli_writes_results(tmp_path):
    assert (
        main(["--dataset", "synthetic", "--trees", "20", "--windows", "10", "--out", str(tmp_path)])
        == 0
    )
    (out,) = tmp_path.glob("*.json")
    data = json.loads(out.read_text())
    assert data["rows"][0]["condition"] == "raw"


def test_attack_can_be_limited_to_a_feature_subset():
    split = split_sessions(make_dataset(n_users=5, sessions_per_user=2, n_movements=15, seed=2))
    attack = LinkageAttack(n_estimators=20, seed=0, features=("dir_sin", "dir_cos")).fit(
        split.enrol
    )
    assert attack.model.n_features_in_ == 2
    r = evaluate_linkage(attack, split.probe, window_movements=5)
    assert r.n_probes > 0
