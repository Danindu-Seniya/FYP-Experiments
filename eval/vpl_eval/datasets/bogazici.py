"""Bogazici University mouse dynamics dataset (Kilic et al., 2021): 24 users.

Source: https://data.mendeley.com/datasets/w6cxr8yc7p (CC BY 4.0).
The paper lists seven raw fields: action type, timestamp, x, y, button, state and
foreground window name.

NOTE: the exact file layout and column headers were not available when this
loader was written (the host was unreachable from the build machine). It matches
columns by alias and treats every CSV under a per-user folder as one session.
Check it against the real files on first download and adjust the aliases;
tests/test_loaders.py documents the assumed format.
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from vpl_eval.schema import Session

from .common import normalise_columns, optional_column, pick_column, rows_to_session

_USER_RE = re.compile(r"user[_-]?(\d+)", re.IGNORECASE)

TIME_ALIASES = ("timestamp", "client_timestamp", "time", "time_ms")
STATE_ALIASES = ("state", "action", "action_type", "event")


def _to_ms(values: pd.Series) -> pd.Series:
    """Accept epoch or relative times in s or ms, or ISO date strings."""
    if not pd.api.types.is_numeric_dtype(values):
        parsed = pd.to_datetime(values, errors="coerce")
        return (parsed - parsed.min()).dt.total_seconds() * 1000.0
    span = float(values.max() - values.min()) if len(values) else 0.0
    # A session of real use spans minutes to hours. If the span looks like
    # seconds (under 1e5), treat it as seconds.
    return values * 1000.0 if span < 1e5 and values.dtype.kind == "f" else values.astype(float)


def load_bogazici(root: Path) -> list[Session]:
    root = Path(root)
    sessions: list[Session] = []
    files = sorted(root.rglob("*.csv"))
    if not files:
        raise FileNotFoundError(f"no CSV files under {root}; see docs/datasets.md")
    for f in files:
        m = _USER_RE.search(str(f.relative_to(root)))
        if not m:
            continue
        user_id = f"bogazici-{int(m.group(1))}"
        df = normalise_columns(pd.read_csv(f))
        sessions.append(
            rows_to_session(
                session_id=f"{user_id}/{f.relative_to(root).as_posix()}",
                user_id=user_id,
                dataset="bogazici",
                t_ms=_to_ms(df[pick_column(df, TIME_ALIASES, "time")]).to_numpy(),
                x=df[pick_column(df, ("x", "x_coordinate", "pos_x"), "x")].to_numpy(),
                y=df[pick_column(df, ("y", "y_coordinate", "pos_y"), "y")].to_numpy(),
                state=df[pick_column(df, STATE_ALIASES, "state")].to_numpy(),
                button=optional_column(df, ("button", "mouse_button")),
            )
        )
    return sessions
