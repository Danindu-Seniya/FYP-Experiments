"""rrweb recordings as sessions, so a site can audit its own replay data.

Layout: one folder per person (any pseudonymous id), one JSON file per
recorded session, holding rrweb's event array as uploaded:

    root/
      7f3a.../2026-12-01T10-00.json     [{"type": 4, ...}, {"type": 3, ...}, ...]
      7f3a.../2026-12-03T15-20.json
      c91e.../...

Only cursor data is read: mouse-move positions (and drag positions) and
mouse-down / mouse-up interactions. Snapshots, DOM, inputs and text are
skipped, so the audit never touches what people typed or saw.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from vpl_eval.schema import Session

# rrweb enums (@rrweb/types 2.x).
INCREMENTAL_SNAPSHOT = 3
SOURCE_MOUSE_MOVE = 1
SOURCE_MOUSE_INTERACTION = 2
SOURCE_DRAG = 12
MOUSE_UP = 0
MOUSE_DOWN = 1


def events_to_session(events: list[dict], session_id: str, user_id: str) -> Session:
    """Cursor samples from one rrweb event array."""
    rows: list[tuple[float, float, float, str]] = []
    for e in events:
        if e.get("type") != INCREMENTAL_SNAPSHOT:
            continue
        data = e.get("data") or {}
        source = data.get("source")
        ts = float(e.get("timestamp", 0))
        if source in (SOURCE_MOUSE_MOVE, SOURCE_DRAG):
            for p in data.get("positions") or []:
                rows.append((ts + float(p.get("timeOffset", 0)), p["x"], p["y"], "m"))
        elif source == SOURCE_MOUSE_INTERACTION and data.get("x") is not None:
            kind = {MOUSE_DOWN: "d", MOUSE_UP: "u"}.get(data.get("type"))
            if kind:
                rows.append((ts, data["x"], data["y"], kind))
    # Stable sort by time: positions arrive batched, a press can come between them.
    rows.sort(key=lambda r: r[0])
    t = np.array([r[0] for r in rows], dtype=np.float64)
    if len(t):
        t = t - t[0]
    return Session(
        session_id=session_id,
        user_id=user_id,
        t=t,
        x=np.array([r[1] for r in rows], dtype=np.float64),
        y=np.array([r[2] for r in rows], dtype=np.float64),
        kind=np.array([r[3] for r in rows], dtype="<U1"),
        dataset="rrweb",
    )


def load_rrweb(root: Path) -> list[Session]:
    root = Path(root)
    files = sorted(root.glob("*/*.json"))
    if not files:
        raise FileNotFoundError(f"no <person>/<session>.json files under {root}")
    sessions = []
    for f in files:
        events = json.loads(f.read_text())
        if isinstance(events, dict):  # {"events": [...]} wrappers are common
            events = events.get("events", [])
        s = events_to_session(events, f"{f.parent.name}/{f.stem}", f.parent.name)
        if len(s):
            sessions.append(s)
    return sessions
