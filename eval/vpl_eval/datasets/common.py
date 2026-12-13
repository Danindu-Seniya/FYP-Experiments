"""Shared conversion from raw mouse-logger rows to the common schema.

SapiMouse, Balabit and Bogazici all log rows of (timestamp, button, state, x, y)
with states such as Move, Drag, Pressed, Released and Scroll. This module maps
them to sample kinds and cleans the known artefacts.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from vpl_eval.schema import Session

# Raw state -> sample kind. Scroll and anything unknown is dropped: scroll is not
# cursor movement and is out of scope for M1.
STATE_TO_KIND = {
    "move": "m",
    "drag": "m",
    "pressed": "d",
    "down": "d",
    "released": "u",
    "up": "u",
}

# Desktop loggers occasionally emit sentinel coordinates (Balabit has 65535).
MAX_COORD = 10_000


def normalise_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Lower-case, strip and snake_case column names so loaders can match aliases."""
    df = df.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    return df


def pick_column(df: pd.DataFrame, aliases: tuple[str, ...], what: str) -> str:
    for a in aliases:
        if a in df.columns:
            return a
    raise KeyError(f"no {what} column; looked for {aliases}, found {list(df.columns)}")


def optional_column(df: pd.DataFrame, aliases: tuple[str, ...]) -> np.ndarray | None:
    for a in aliases:
        if a in df.columns:
            return df[a].to_numpy()
    return None


def rows_to_session(
    *,
    session_id: str,
    user_id: str,
    dataset: str,
    t_ms: np.ndarray,
    x: np.ndarray,
    y: np.ndarray,
    state: np.ndarray,
    button: np.ndarray | None = None,
    meta: dict[str, str] | None = None,
) -> Session:
    kinds = np.array([STATE_TO_KIND.get(str(s).strip().lower(), "") for s in state], dtype="<U1")
    if button is not None:
        # Balabit and SapiMouse log wheel events as button=Scroll, state=Up/Down.
        # Without this check they would be read as presses and releases.
        is_scroll = np.array(["scroll" in str(b).lower() for b in button])
        kinds[is_scroll] = ""
    t_ms = np.asarray(t_ms, dtype=np.float64)
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)

    keep = (
        (kinds != "")
        & np.isfinite(t_ms)
        & np.isfinite(x)
        & np.isfinite(y)
        & (x >= 0)
        & (y >= 0)
        & (x < MAX_COORD)
        & (y < MAX_COORD)
    )
    t_ms, x, y, kinds = t_ms[keep], x[keep], y[keep], kinds[keep]

    # Stable sort: loggers sometimes write equal or slightly out-of-order times.
    order = np.argsort(t_ms, kind="stable")
    t_ms, x, y, kinds = t_ms[order], x[order], y[order], kinds[order]
    if len(t_ms):
        t_ms = t_ms - t_ms[0]

    return Session(
        session_id=session_id,
        user_id=user_id,
        t=t_ms,
        x=x,
        y=y,
        kind=kinds,
        dataset=dataset,
        meta=dict(meta or {}),
    )
