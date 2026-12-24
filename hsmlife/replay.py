"""Replay a schedule of policy runs on recorded lifecycles (the rules of experiments/e12_trace_replay).

A file is copied at the first run at least a seconds after its creation, if it still exists at that run. Its
unprotected time ends at the earlier of its copy and its deletion. Only files created at or before a cutoff are
replayed, chosen so that every included file's copy time lies inside the window; each included file's outcome is
then observed and no survival estimate is used. Deletions inferred from inode reuse are placed at the end of their
interval (T_hi) unless use='T_lo'.
"""
import numpy as np


def birth_cutoff(logged_runs, t1, a, margin=6 * 3600.0):
    """Latest creation time whose copy time lies inside the window: min(t1 - a - margin, last run before t1 - a)."""
    r = np.asarray(logged_runs, dtype=float)
    return float(min(t1 - a - margin, r[r < t1].max() - a))


def replay(L, runs, a, cut, use="T_hi"):
    """Return C (fraction copied) and V (exposure, seconds), by volume and by count, for files created by cut."""
    runs = np.sort(np.asarray(runs, dtype=float))
    tc_all = L.tc.to_numpy(); inc = tc_all <= cut
    if not inc.any():
        raise ValueError("no file was created before the cutoff")
    tc = tc_all[inc]; b = L.bytes.to_numpy().astype(float)[inc]
    sizes = bool(np.all(np.isfinite(b)))        # without sizes only the results by count are given
    st = L.status.astype(str).to_numpy()[inc]
    death = np.where(st == "censored", np.inf, tc + L[use].to_numpy()[inc])
    due = tc + a
    k = np.searchsorted(runs, due, side="left")
    if k.min() < 1 or k.max() >= len(runs):
        raise ValueError("the runs do not cover every due time (a run before the first and after the last)")
    c = runs[k]
    copied = death > c
    u = np.minimum(death, c) - tc
    vol = lambda x: float((b * x).sum() / b.sum()) if sizes else float("nan")
    return {"C_bytes": vol(copied), "V_bytes_s": vol(u), "C_count": float(copied.mean()), "V_count_s": float(u.mean()),
            "files": int(inc.sum()), "bytes": float(b.sum()) if sizes else float("nan")}


def periodic(t0, t1, p, phase=0.0, pad=3):
    """Runs every p seconds from t0 - pad*p + phase to t1 + pad*p."""
    return np.arange(t0 - pad * p + phase, t1 + pad * p, p)


def replay_periodic(L, t0, t1, a, p, cut, phases=72, use="T_hi"):
    """Replay runs every p seconds, averaged over evenly spaced phases (this imposes assumption (A3))."""
    keys = ("C_bytes", "V_bytes_s", "C_count", "V_count_s")
    acc = dict.fromkeys(keys, 0.0)
    for phi in np.arange(phases) * p / phases:
        r = replay(L, periodic(t0, t1, p, phi), a, cut, use)
        for k in keys:
            acc[k] += r[k] / phases
    acc.update(files=r["files"], bytes=r["bytes"])
    return acc
