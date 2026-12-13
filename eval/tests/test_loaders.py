import numpy as np
import pytest

from vpl_eval.datasets import load_balabit, load_bogazici, load_sapimouse


def test_sapimouse_reads_users_and_labels_enrol_and_probe(fixtures):
    sessions = load_sapimouse(fixtures / "sapimouse")
    assert {s.user_id for s in sessions} == {"sapimouse-1", "sapimouse-2"}
    splits = sorted(s.meta["split"] for s in sessions if s.user_id == "sapimouse-1")
    assert splits == ["enrol", "probe"]
    enrol = next(s for s in sessions if s.meta["split"] == "enrol" and s.user_id == "sapimouse-1")
    assert list(enrol.kind) == ["m"] * 5 + ["d", "u"]
    assert enrol.t[0] == 0 and enrol.t[-1] == 150


def test_balabit_converts_seconds_drops_sentinels_and_scroll(fixtures):
    (s,) = load_balabit(fixtures / "balabit")
    assert s.user_id == "balabit-7"
    assert np.all(s.x < 10_000)  # 65535 sentinel removed
    assert list(s.kind) == ["m", "m", "m", "m", "d", "u"]  # scroll removed
    assert s.t[1] == pytest.approx(16.0)  # seconds -> ms


def test_bogazici_assumed_format(fixtures):
    # Assumed column layout; see the note in vpl_eval/datasets/bogazici.py.
    (s,) = load_bogazici(fixtures / "bogazici")
    assert s.user_id == "bogazici-3"
    assert list(s.kind) == ["m", "m", "m", "d"]
    assert s.t[0] == 0 and s.t[-1] == 100


def test_missing_folder_explains_itself(tmp_path):
    with pytest.raises(FileNotFoundError, match="datasets.md"):
        load_sapimouse(tmp_path)
