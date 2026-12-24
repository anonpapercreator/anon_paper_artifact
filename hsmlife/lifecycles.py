"""Reduced audit records -> file lifecycles (the rules of experiments/e10_multi_fs/pipeline.lifecycles).

A lifecycle begins at a CREATE record and follows the file's key (a keyed hash of file system, inode and
generation). It ends at the first UNLINK with link count 1 (status 'death'), at the next CREATE on the same key
(status 'reuse': the deletion lies between the last recorded event and that create), or at the end of the window
(status 'censored'). bytes is the largest size recorded at a write close or unlink. Only files created inside the
window are kept, so no file has an unknown age.

Output columns: key, tc (creation time), td, tlast, bytes, tnext, status, T_hi (age at deletion, at the next
create for 'reuse', or at the end of the window), T_lo (age at the last recorded event for 'reuse'; else T_hi),
prefix (directory tree).
"""
import numpy as np
import pandas as pd


def build(A, t1):
    """A: arrays from hsmlife.records.load (consumed); t1: end of the window (epoch seconds)."""
    t, key, ev, size, nl, pre = A.pop("t"), A.pop("key"), A.pop("ev"), A.pop("size"), A.pop("nlink"), A.pop("prefix")
    if not (ev == 0).any():
        raise ValueError("no CREATE records in the window")
    o = np.lexsort((t, key))
    t = t[o]; key = key[o]; ev = ev[o]; size = size[o]; nl = nl[o]; pre = pre[o]
    newkey = np.r_[True, key[1:] != key[:-1]]; isc = ev == 0
    lcid = np.cumsum(isc)
    keystart_lc = np.maximum.accumulate(np.where(newkey, lcid - isc, 0))
    sel = lcid > keystart_lc                      # records after a CREATE of the same key
    ci = np.flatnonzero(isc)
    gstart = np.r_[True, (key[ci][1:] != key[ci][:-1]) | (t[ci][1:] != t[ci][:-1])]
    first = ci[np.maximum.accumulate(np.where(gstart, np.arange(len(ci)), 0))]
    lcc, prc = lcid[ci], pre[first]
    lc = lcid[sel]; tt = t[sel]; ee = ev[sel]; ss = size[sel]; nn = nl[sel]; kk = key[sel]
    n = lc.max() + 1
    tc = np.full(n, np.nan); tc[lc[ee == 0]] = tt[ee == 0]
    pf = np.zeros(n, dtype=np.uint64); pf[lcc] = prc
    dm = (ee == 2) & (nn == 1); td = np.full(n, np.inf); np.minimum.at(td, lc[dm], tt[dm])
    tlast = np.full(n, -np.inf); np.maximum.at(tlast, lc, tt)
    b = np.zeros(n); mm = (ee == 1) | (ee == 2)
    with np.errstate(invalid="ignore"):            # a missing size gives NaN; survival then gives the count curve only
        np.maximum.at(b, lc[mm], ss[mm])
    ck = np.zeros(n, dtype=np.uint64); ck[lc[ee == 0]] = kk[ee == 0]
    ids = np.unique(lc)
    L = pd.DataFrame({"key": ck[ids], "tc": tc[ids], "td": td[ids], "tlast": tlast[ids], "bytes": b[ids], "prefix": pf[ids]})
    L = L.sort_values(["key", "tc"], kind="mergesort", ignore_index=True)
    L["tnext"] = L.groupby("key").tc.shift(-1)
    L["td"] = L.td.replace(np.inf, np.nan)
    st = np.where(L.td.notna(), 0, np.where(L.tnext.notna(), 1, 2))
    L["status"] = pd.Categorical.from_codes(st, ["death", "reuse", "censored"])
    L["T_hi"] = np.where(st == 0, L.td - L.tc, np.where(st == 1, L.tnext - L.tc, t1 - L.tc))
    L["T_lo"] = np.where(st == 1, L.tlast - L.tc, L.T_hi)
    if (L.T_hi < 0).any():
        raise ValueError("negative lifetimes: records out of order or the window end is too early")
    return L[["key", "tc", "td", "tlast", "bytes", "tnext", "status", "T_hi", "T_lo", "prefix"]]
