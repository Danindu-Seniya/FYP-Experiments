"""SapiMouse (Antal et al., 2021): 120 users, a 3 min and a 1 min session each.

Source: https://www.ms.sapientia.ro/~manyi/sapimouse/sapimouse.html
Layout after unzipping: <root>/user<N>/session_<date>_<3min|1min>.csv with columns
"client timestamp,button,state,x,y" and timestamps in milliseconds.

The 3 min session is labelled split=enrol and the 1 min session split=probe, which
is the protocol the linkage experiment uses.
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from vpl_eval.schema import Session

from .common import normalise_columns, optional_column, pick_column, rows_to_session

_USER_RE = re.compile(r"user(\d+)$", re.IGNORECASE)


def load_sapimouse(root: Path) -> list[Session]:
    root = Path(root)
    sessions: list[Session] = []
    user_dirs = sorted(p for p in root.rglob("*") if p.is_dir() and _USER_RE.search(p.name))
    if not user_dirs:
        raise FileNotFoundError(f"no user<N> folders under {root}; see docs/datasets.md")
    for user_dir in user_dirs:
        user_id = f"sapimouse-{_USER_RE.search(user_dir.name).group(1)}"  # type: ignore[union-attr]
        for csv in sorted(user_dir.glob("*.csv")):
            name = csv.stem.lower()
            split = "enrol" if "3min" in name else "probe" if "1min" in name else ""
            df = normalise_columns(pd.read_csv(csv))
            sessions.append(
                rows_to_session(
                    session_id=f"{user_id}/{csv.stem}",
                    user_id=user_id,
                    dataset="sapimouse",
                    t_ms=df[pick_column(df, ("client_timestamp", "timestamp"), "time")].to_numpy(),
                    x=df[pick_column(df, ("x",), "x")].to_numpy(),
                    y=df[pick_column(df, ("y",), "y")].to_numpy(),
                    state=df[pick_column(df, ("state",), "state")].to_numpy(),
                    button=optional_column(df, ("button",)),
                    meta={"split": split} if split else {},
                )
            )
    return sessions
