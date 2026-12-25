"""Loaders that turn public mouse datasets into the common Session schema."""

from collections.abc import Callable
from pathlib import Path

from vpl_eval.schema import Session

from .balabit import load_balabit
from .bogazici import load_bogazici
from .rrweb import load_rrweb
from .sapimouse import load_sapimouse

LOADERS: dict[str, Callable[[Path], list[Session]]] = {
    "sapimouse": load_sapimouse,
    "balabit": load_balabit,
    "bogazici": load_bogazici,
    "rrweb": load_rrweb,
}

__all__ = ["LOADERS", "load_balabit", "load_bogazici", "load_rrweb", "load_sapimouse"]
