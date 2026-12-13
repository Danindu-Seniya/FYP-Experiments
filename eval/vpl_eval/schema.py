"""Common cursor trajectory schema, mirrored from packages/core/src/schema.ts.

A session is a time-ordered list of samples (t in ms from session start, x, y, kind)
where kind is "m" (move), "d" (button pressed) or "u" (button released). See
docs/trajectory-schema.md.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

KINDS = ("m", "d", "u")


@dataclass
class Session:
    session_id: str
    user_id: str
    t: np.ndarray  # float64 milliseconds from session start
    x: np.ndarray  # float64
    y: np.ndarray  # float64
    kind: np.ndarray  # str, one of KINDS
    dataset: str = ""
    # Loader-specific labels such as {"split": "enrol"} for SapiMouse's 3 min session.
    meta: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        n = len(self.t)
        if not (len(self.x) == len(self.y) == len(self.kind) == n):
            raise ValueError(f"{self.session_id}: column lengths differ")
        if n and np.any(np.diff(self.t) < 0):
            raise ValueError(f"{self.session_id}: samples are not in time order")
        bad = set(np.unique(self.kind)) - set(KINDS)
        if bad:
            raise ValueError(f"{self.session_id}: unknown sample kinds {sorted(bad)}")

    def __len__(self) -> int:
        return len(self.t)

    @property
    def duration_ms(self) -> float:
        return float(self.t[-1] - self.t[0]) if len(self) else 0.0

    def slice(self, start: int, end: int, suffix: str) -> Session:
        """A new session holding samples [start, end), with times re-based to 0."""
        t = self.t[start:end]
        t0 = t[0] if len(t) else 0.0
        return Session(
            session_id=f"{self.session_id}{suffix}",
            user_id=self.user_id,
            t=t - t0,
            x=self.x[start:end].copy(),
            y=self.y[start:end].copy(),
            kind=self.kind[start:end].copy(),
            dataset=self.dataset,
            meta=dict(self.meta),
        )


def to_wire(session: Session) -> str:
    """One JSONL line in the format packages/core/src/jsonl.ts reads."""
    samples = [
        [float(t), float(x), float(y), str(k)]
        for t, x, y, k in zip(session.t, session.x, session.y, session.kind, strict=True)
    ]
    return json.dumps(
        {"session_id": session.session_id, "user_id": session.user_id, "samples": samples},
        separators=(",", ":"),
    )


def from_wire(line: str, dataset: str = "", meta: dict[str, str] | None = None) -> Session:
    raw = json.loads(line)
    samples = raw["samples"]
    arr = np.array([s[:3] for s in samples], dtype=np.float64).reshape(-1, 3)
    return Session(
        session_id=raw["session_id"],
        user_id=raw.get("user_id", ""),
        t=arr[:, 0],
        x=arr[:, 1],
        y=arr[:, 2],
        kind=np.array([s[3] for s in samples], dtype="<U1"),
        dataset=dataset,
        meta=dict(meta or {}),
    )


def write_jsonl(sessions: Iterable[Session], path: Path) -> None:
    with path.open("w", encoding="utf-8") as f:
        for s in sessions:
            f.write(to_wire(s) + "\n")


def read_jsonl(path: Path) -> Iterator[Session]:
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield from_wire(line)
