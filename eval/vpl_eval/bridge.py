"""Run the TypeScript filter (packages/core) on Python sessions.

The harness never re-implements a filter in Python: it pipes sessions through
the same code the rrweb plugin runs in the browser, via the vpl-transform CLI.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from vpl_eval.schema import Session, from_wire, to_wire

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CLI = REPO_ROOT / "packages" / "core" / "dist" / "bin" / "cli.js"


def cli_path() -> Path:
    return Path(os.environ.get("VPL_TRANSFORM_CLI", DEFAULT_CLI))


def apply_transform(
    sessions: list[Session],
    transform: str,
    seed: int = 0,
    params: dict[str, object] | None = None,
) -> list[Session]:
    cli = cli_path()
    node = shutil.which("node")
    if node is None:
        raise RuntimeError("node is not on PATH; it is needed to run the TypeScript filter")
    if not cli.exists():
        raise RuntimeError(f"{cli} not found; run `npm install && npm run build` at the repo root")
    payload = "".join(to_wire(s) + "\n" for s in sessions)
    proc = subprocess.run(
        [
            node,
            str(cli),
            "--transform",
            transform,
            "--seed",
            str(seed),
            "--params",
            json.dumps(params or {}),
        ],
        input=payload,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"vpl-transform failed: {proc.stderr.strip()}")
    lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
    if len(lines) != len(sessions):
        raise RuntimeError(f"vpl-transform returned {len(lines)} sessions for {len(sessions)}")
    return [
        from_wire(line, dataset=src.dataset, meta=src.meta)
        for line, src in zip(lines, sessions, strict=True)
    ]
