import json
import shutil

import pytest

from vpl_eval.audit import main, run_audit
from vpl_eval.bridge import cli_path
from vpl_eval.datasets.rrweb import events_to_session, load_rrweb
from vpl_eval.synthetic import make_dataset

needs_cli = pytest.mark.skipif(
    shutil.which("node") is None or not cli_path().exists(), reason="TypeScript CLI not built"
)


def to_rrweb(session, base=1_700_000_000_000, batch_ms=500):
    """The events rrweb would record for a session: batched moves, presses and clicks."""
    events = [{"type": 4, "timestamp": base, "data": {"href": "https://x.test/"}}]
    buf = []

    def flush(now):
        if buf:
            ts = max(now, buf[-1][0])
            positions = [{"x": x, "y": y, "id": 1, "timeOffset": t - ts} for t, x, y in buf]
            events.append(
                {"type": 3, "timestamp": ts, "data": {"source": 1, "positions": positions}}
            )
            buf.clear()

    for t, x, y, k in zip(session.t, session.x, session.y, session.kind, strict=True):
        t = base + int(round(t))
        if buf and t - buf[0][0] >= batch_ms:
            flush(t)
        if k == "m":
            buf.append((t, float(x), float(y)))
            continue
        flush(t)
        kind = 1 if k == "d" else 0
        events.append(
            {
                "type": 3,
                "timestamp": t,
                "data": {"source": 2, "type": kind, "id": 1, "x": x, "y": y},
            }
        )
        if k == "u":
            events.append(
                {
                    "type": 3,
                    "timestamp": t,
                    "data": {"source": 2, "type": 2, "id": 1, "x": x, "y": y},
                }
            )
    flush(events[-1]["timestamp"])
    events.append({"type": 3, "timestamp": base + 1, "data": {"source": 5, "text": "secret"}})
    return events


def write_recordings(root, sessions):
    for s in sessions:
        d = root / s.user_id
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{s.session_id.replace('/', '_')}.json").write_text(json.dumps(to_rrweb(s)))


def test_rrweb_round_trip_keeps_cursor_samples():
    s = make_dataset(n_users=1, sessions_per_user=1, n_movements=5, seed=3)[0]
    back = events_to_session(to_rrweb(s), "a", "u")
    # rrweb stores whole milliseconds; everything else survives.
    assert len(back) == len(s)
    assert list(back.kind) == list(s.kind)
    assert back.x.tolist() == pytest.approx(s.x.tolist())


@needs_cli
def test_audit_reports_raw_and_filtered_linkage(tmp_path):
    write_recordings(tmp_path, make_dataset(n_users=6, sessions_per_user=3, seed=1))
    sessions = load_rrweb(tmp_path)
    assert {s.dataset for s in sessions} == {"rrweb"}
    report = run_audit(sessions, "resynth", window=10, trees=30)
    raw, filt = report.rows
    assert report.people == 6 and report.split == "last-session"
    assert raw.chance_top1 == pytest.approx(1 / 6)
    # Synthetic people differ strongly, so raw linkage is far above chance.
    assert raw.top1_window > 2 * raw.chance_top1
    assert 0 <= filt.top1_whole <= 1
    assert "times chance" in report.verdict()

    out = tmp_path / "audit.md"
    assert (
        main(["--root", str(tmp_path), "--trees", "20", "--window", "10", "--out", str(out)]) == 0
    )
    assert out.read_text().startswith("# Cursor re-identification audit")
    assert json.loads(out.with_suffix(".json").read_text())["people"] == 6


def test_audit_needs_several_people():
    with pytest.raises(ValueError, match="at least 3 people"):
        run_audit(make_dataset(n_users=2, sessions_per_user=2, seed=0))
