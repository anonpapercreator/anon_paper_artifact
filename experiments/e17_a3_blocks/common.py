"""e17: helpers shared by analyse_w1.py and analyse_w3.py.

Unregistered analyses requested in the internal review (December 23, 2026):
  (1) assumption (A3): mean wait of due data against E[P^2]/(2E[P]); dependence of the next interval on load;
  (2) intervals from a two-way (pigeonhole) bootstrap over directory trees and creation days (Owen 2007);
  (3) the tail of the delay from creation to selection, and the distribution over time of unprotected volume.
"""
import re
import numpy as np, pandas as pd
from scipy.stats import spearmanr

H = 3600.0; DAY = 86400.0; A_THR = 1800.0
PAT1 = re.compile(r"(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d+ .*?[Pp]olicy '?([A-Za-z0-9]+)_migrate_policy'? submitted (\d+|no) records")
PAT2 = re.compile(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d+ .*"policy_name":"([A-Za-z0-9]+)_migrate_policy".*No records submitted')


def runs_with_counts(paths, offset_s=0.0):
    """{FS NAME (upper): (times, records submitted)}; one entry per distinct time, as e12 and e15 parse them."""
    d = {}
    for p in paths:
        for line in open(p, errors='replace'):
            m = PAT1.search(line); n = None
            if m:
                n = 0 if m.group(3) == 'no' else int(m.group(3))
            else:
                m = PAT2.search(line); n = 0 if m else None
            if m:
                t = (pd.Timestamp(m.group(1)) - pd.Timestamp('1970-01-01')) / pd.Timedelta(seconds=1) - offset_s
                d.setdefault(m.group(2).upper(), {})[t] = n
    out = {}
    for k, v in d.items():
        t = np.array(sorted(v)); out[k] = (t, np.array([v[x] for x in t], dtype=float))
    return out


def day_weights_iid(rng, nd):
    """Multinomial count of each creation day (pigeonhole bootstrap, one factor)."""
    return rng.multinomial(nd, np.full(nd, 1.0 / nd)).astype(float)


def day_weights_block(rng, nd, L):
    """Circular block bootstrap of days: nd // L blocks of L consecutive days; returns the count of each day."""
    nb = nd // L; s = rng.integers(0, nd, nb)
    idx = (s[:, None] + np.arange(L)[None, :]) % nd
    return np.bincount(idx.ravel(), minlength=nd).astype(float)


def wpct(x, w, qs):
    """Weighted percentiles (inverse of the weighted empirical distribution function) and the maximum."""
    k = w > 0; x = x[k]; w = w[k]
    o = np.argsort(x, kind='mergesort'); x = x[o]; c = np.cumsum(w[o]); c = c / c[-1]
    return [float(x[min(np.searchsorted(c, q), len(x) - 1)]) for q in qs] + [float(x[-1])]


def vt_minutes(tc, end, b, t0, nmin):
    """Unprotected volume (bytes) in each minute bin from t0: files contribute from tc to end."""
    i0 = np.clip(((tc - t0) // 60).astype(np.int64), 0, nmin); i1 = np.clip(((end - t0) // 60).astype(np.int64), 0, nmin)
    d = np.bincount(i0, b, nmin + 1) - np.bincount(i1, b, nmin + 1)
    return np.cumsum(d)[:nmin]


def load_test(times, counts, tc, b, t0, t1, nshift=1000, seed=17):
    """Spearman correlation of each interval P_k = r_{k+1} - r_k with (i) the records submitted at r_k and
    (ii) the bytes created in [r_{k-1}, r_k); p-values from circular shifts of the covariate series."""
    w = (times >= t0) & (times < t1); r = times[w]; n_k = counts[w]
    P = np.diff(r)
    Bk = np.bincount(np.searchsorted(r, tc, side='right'), b, len(r) + 1)[1:len(r)]   # bytes born in [r_{k-1}, r_k), k=1..n-1
    rng = np.random.default_rng(seed); res = {'runs': int(len(r))}
    for name, x, y in (('records_vs_next_interval', n_k[:-1], P), ('bytes_created_vs_next_interval', Bk[:-1], P[1:])):
        rho = spearmanr(x, y).statistic
        sh = rng.integers(1, len(x), nshift)
        null = np.array([spearmanr(np.roll(x, s), y).statistic for s in sh])
        res[name] = {'n': int(len(x)), 'rho': float(rho), 'p_shift': float((1 + np.sum(np.abs(null) >= abs(rho))) / (1 + nshift)),
                     'null_abs_95': float(np.percentile(np.abs(null), 95))}
    return res
