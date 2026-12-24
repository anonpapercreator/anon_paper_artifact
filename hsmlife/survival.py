"""Kaplan-Meier survival curves of written data, by volume (each file weighted by its size) or by count.

The estimator is the one of experiments/e10_multi_fs/pipeline.KM: events are deletions (recorded or inferred), the
files still present at the end of the window are censored, and the curve is evaluated on a regular age grid.
"""
import numpy as np


def grid(horizon, step=60.0):
    """Ages 0, step, ..., horizon (seconds)."""
    n = int(round(horizon / step))
    return np.linspace(0, n * step, n + 1)


class KM:
    def __init__(self, T, deleted, ages):
        T = np.asarray(T, dtype=float); E = np.asarray(deleted, dtype=float)
        if len(T) == 0 or len(T) != len(E):
            raise ValueError("T and deleted must be non-empty and of equal length")
        if not np.all(np.isfinite(T)) or (T < 0).any():
            raise ValueError("lifetimes must be finite and nonnegative")
        self.E = E; self.ages = np.asarray(ages, dtype=float)
        ut, g = np.unique(T, return_inverse=True)
        self.g, self.ng = g.ravel(), len(ut)
        self.gi = np.searchsorted(ut, self.ages, side="right") - 1

    def S(self, w=None):
        """Survival curve on the age grid. w: per-file weights (file sizes for the curve by volume)."""
        w = np.ones(len(self.E)) if w is None else np.asarray(w, dtype=float)
        if not np.all(np.isfinite(w)) or (w < 0).any():
            raise ValueError("weights must be finite and nonnegative; a missing file size gives NaN")
        if w.sum() <= 0:
            raise ValueError("weights sum to zero")
        wd = np.bincount(self.g, w * self.E, self.ng); wa = np.bincount(self.g, w, self.ng)
        at_risk = w.sum() - np.r_[0, np.cumsum(wa)[:-1]]
        S = np.cumprod(1 - np.divide(wd, at_risk, out=np.zeros_like(wd), where=at_risk > 0))
        return np.where(self.gi >= 0, S[np.maximum(self.gi, 0)], 1.0)


def from_lifecycles(L, ages, use="T_hi"):
    """(S by volume, S by count) from a lifecycle table. use='T_lo' places inferred deletions at the earliest time.
    S by volume is None when a file size is missing."""
    km = KM(L[use].to_numpy(), (L.status.astype(str) != "censored").to_numpy(), ages)
    b = L.bytes.to_numpy(dtype=float)
    return (km.S(b) if np.all(np.isfinite(b)) else None), km.S()
