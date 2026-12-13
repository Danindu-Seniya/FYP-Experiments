"""Analytics utility: how much a filter changes what analysts use.

All metrics compare a raw session with the same session after filtering.

* Heatmap distance: sliced Wasserstein distance, in pixels, between the raw and
  filtered cursor-position clouds. It approximates the Earth Mover's Distance
  between the two heatmaps (Bonneel et al., 2015) without a 2-D transport solver.
  0 = same heatmap; it reads as "how far, on average, cursor mass moved".
* Heatmap overlap: histogram intersection on a 32 px grid (1 = identical).
* Clicks unchanged: share of sessions whose presses and releases are identical.
  Rage clicks, dead clicks and click heatmaps depend only on these.
* Time-to-click error: for each press, the time from the start of the movement
  that led to it. Analysts read this as hesitation.
* Path length ratio: filtered / raw distance travelled ("mouse distance").
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

from vpl_eval.schema import Session
from vpl_eval.segment import segment

GRID_PX = 32


def sliced_wasserstein(a: np.ndarray, b: np.ndarray, n_proj: int = 64, seed: int = 0) -> float:
    """Sliced 1-Wasserstein distance between two 2-D point clouds (uniform weights)."""
    if len(a) == 0 or len(b) == 0:
        return float("nan")
    rng = np.random.default_rng(seed)
    angles = rng.uniform(0, np.pi, n_proj)
    dirs = np.c_[np.cos(angles), np.sin(angles)]
    q = np.linspace(0, 1, 256)
    total = 0.0
    for d in dirs:
        pa = np.quantile(a @ d, q)
        pb = np.quantile(b @ d, q)
        total += float(np.mean(np.abs(pa - pb)))
    return total / n_proj


def heatmap_overlap(a: np.ndarray, b: np.ndarray, cell: int = GRID_PX) -> float:
    if len(a) == 0 or len(b) == 0:
        return float("nan")
    ka = np.floor(a / cell).astype(np.int64)
    kb = np.floor(b / cell).astype(np.int64)
    keys = np.vstack([ka, kb])
    _, inv = np.unique(keys, axis=0, return_inverse=True)
    inv = inv.ravel()
    ha = np.bincount(inv[: len(ka)], minlength=inv.max() + 1) / len(ka)
    hb = np.bincount(inv[len(ka) :], minlength=inv.max() + 1) / len(kb)
    return float(np.minimum(ha, hb).sum())


def _moves(s: Session) -> np.ndarray:
    m = s.kind == "m"
    return np.c_[s.x[m], s.y[m]]


def _time_to_click(s: Session) -> dict[float, float]:
    """Press time -> duration of the movement that ended at it."""
    out = {}
    for m in segment(s, min_samples=2):
        if m.ends_in_press:
            press_t = float(s.t[m.end])
            out[round(press_t, 3)] = press_t - float(s.t[m.start])
    return out


def _path_length(s: Session) -> float:
    total = 0.0
    for m in segment(s, min_samples=2):
        total += float(np.hypot(np.diff(s.x[m.start : m.end]), np.diff(s.y[m.start : m.end])).sum())
    return total


@dataclass
class UtilityReport:
    heatmap_swd_px: float
    heatmap_overlap: float
    clicks_unchanged: float
    time_to_click_error_ms: float
    path_length_ratio: float

    def to_dict(self) -> dict[str, float]:
        return asdict(self)


def utility_report(before: list[Session], after: list[Session]) -> UtilityReport:
    swd, ov, same, ttc, plr = [], [], 0, [], []
    for i, (a, b) in enumerate(zip(before, after, strict=True)):
        ma, mb = _moves(a), _moves(b)
        swd.append(sliced_wasserstein(ma, mb, seed=i))
        ov.append(heatmap_overlap(ma, mb))
        pa, pb = a.kind != "m", b.kind != "m"
        same += int(
            pa.sum() == pb.sum()
            and np.allclose(np.c_[a.t[pa], a.x[pa], a.y[pa]], np.c_[b.t[pb], b.x[pb], b.y[pb]])
        )
        ta, tb = _time_to_click(a), _time_to_click(b)
        ttc.extend(abs(ta[k] - tb[k]) for k in ta.keys() & tb.keys())
        la = _path_length(a)
        if la > 0:
            plr.append(_path_length(b) / la)
    return UtilityReport(
        heatmap_swd_px=float(np.nanmean(swd)) if swd else float("nan"),
        heatmap_overlap=float(np.nanmean(ov)) if ov else float("nan"),
        clicks_unchanged=same / len(before) if before else float("nan"),
        time_to_click_error_ms=float(np.mean(ttc)) if ttc else float("nan"),
        path_length_ratio=float(np.mean(plr)) if plr else float("nan"),
    )
