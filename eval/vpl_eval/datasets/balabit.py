"""Balabit Mouse Dynamics Challenge (Fulop et al., 2016): 10 users.

Source: https://github.com/balabit/Mouse-Dynamics-Challenge
Layout: <root>/training_files/user<N>/session_<id> (CSV without extension) with
columns "record timestamp,client timestamp,button,state,x,y", times in seconds.

Only training_files are loaded: every one of them is a genuine session of its
user. Test files mix in other users by design and are left out of linkage.
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from vpl_eval.schema import Session

from .common import normalise_columns, optional_column, pick_column, rows_to_session

_USER_RE = re.compile(r"user(\d+)$", re.IGNORECASE)


def load_balabit(root: Path) -> list[Session]:
    root = Path(root)
    train = root / "training_files"
    if not train.is_dir():
        raise FileNotFoundError(f"{train} not found; see docs/datasets.md")
    sessions: list[Session] = []
    for user_dir in sorted(p for p in train.iterdir() if p.is_dir() and _USER_RE.search(p.name)):
        user_id = f"balabit-{_USER_RE.search(user_dir.name).group(1)}"  # type: ignore[union-attr]
        for f in sorted(p for p in user_dir.iterdir() if p.is_file()):
            df = normalise_columns(pd.read_csv(f))
            seconds = df[pick_column(df, ("client_timestamp", "record_timestamp"), "time")]
            sessions.append(
                rows_to_session(
                    session_id=f"{user_id}/{f.name}",
                    user_id=user_id,
                    dataset="balabit",
                    t_ms=seconds.to_numpy() * 1000.0,
                    x=df[pick_column(df, ("x",), "x")].to_numpy(),
                    y=df[pick_column(df, ("y",), "y")].to_numpy(),
                    state=df[pick_column(df, ("state",), "state")].to_numpy(),
                    button=optional_column(df, ("button",)),
                )
            )
    return sessions
