"""e20 step 2: replay of the first month (W1) when the policy measures age from the access time.

The production policy selects a file when its age, measured from its access time, exceeds a = 30 min (Section 7.2).
The e12/e17 replay measures age from creation. A read updates the access time, so a read before the first eligible
run postpones selection. Three variants of the access time:
  create    the access time stays at creation (no updates; the e12/e17 replay)
  strict    every user read close sets the access time to its own time
  relatime  the first read after creation sets it; a later read sets it only 24 h or more after the last update
            (Storage Scale -S relatime, with no rewrite after creation as in (A6))
Schedules: the logged runs of each file system, and synthetic runs every 6 h and every 1 h at 12 phases each.

Per file: selection c = first run at which (run time - access time) >= a; copied if the file is still alive at c;
exposure = min(death, c) - creation. Births up to the e12 cutoff min(T1 - a - 6 h, last logged run in window - a).
Reads are observed only up to T1; the output reports the bytes whose selection falls after T1 in the strict variant.

usage: python3 replay.py CACHE OUT_JSON
"""
import json, os, sys, time
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'e17_a3_blocks')); sys.path.insert(0, os.path.join(HERE, '..', 'e10_multi_fs'))
from common import H, DAY, A_THR, runs_with_counts   # noqa: E402

T0 = pd.Timestamp('2026-08-28').timestamp(); T1 = pd.Timestamp('2026-09-27').timestamp()
LOG = 'data/policy_log/policy_log.txt'
LAB = {'A': 'A', 'D': 'D', 'E': 'E', 'F': 'F', 'G': 'G', 'H': 'H', 'I': 'I'}
NPH = 12; MS = 1000.0; SH = 10 ** 10
cache, outp = sys.argv[1], sys.argv[2]
RUNS = runs_with_counts([LOG])
t_start = time.time()


def relatime_filter(lid, t):
    """Keep the first read of each lifecycle and each later read >= 24 h after the last kept one."""
    keep = np.zeros(len(t), dtype=bool)
    if len(t) == 0: return keep
    first = np.r_[True, lid[1:] != lid[:-1]]
    keep[first] = True
    key = lid.astype(np.int64) * SH + np.round((t - (T0 - 60 * DAY)) * MS).astype(np.int64)
    seg_end = np.r_[np.flatnonzero(first)[1:], len(t)]
    seg_of = np.cumsum(first) - 1
    cur = np.flatnonzero(first)                       # index of last kept read, per lifecycle with reads
    while len(cur):
        tgt = lid[cur].astype(np.int64) * SH + np.round((t[cur] + DAY - (T0 - 60 * DAY)) * MS).astype(np.int64)
        nxt = np.searchsorted(key, tgt, side='left')
        ok = nxt < seg_end[seg_of[cur]]
        cur = nxt[ok]; keep[cur] = True
    return keep


def select(tc, nxt_run, lid_r, t_r, starts, has):
    """Selection time per file. nxt_run(x) = first run time >= x. Reads (lid_r, t_r) sorted by (lid, t);
    starts[i] = first read index of file i (or -1). has: files with at least one read."""
    c = nxt_run(tc + A_THR)
    idx = np.flatnonzero(has)
    if len(idx) == 0: return c
    key = lid_r.astype(np.int64) * SH + np.round((t_r - (T0 - 60 * DAY)) * MS).astype(np.int64)
    A = tc[idx].copy(); cc = c[idx].copy(); act = np.ones(len(idx), dtype=bool); it = 0
    while act.any():
        it += 1
        ii = np.flatnonzero(act)
        cap = np.where(np.isfinite(cc[ii]), cc[ii], T1 + 400 * DAY)
        q = idx[ii].astype(np.int64) * SH + np.round((cap - (T0 - 60 * DAY)) * MS).astype(np.int64)
        pos = np.searchsorted(key, q, side='right') - 1
        valid = (pos >= starts[idx[ii]]) & (pos >= 0)
        tr = np.where(valid, t_r[np.clip(pos, 0, None)], -np.inf)
        upd = valid & (tr > A[ii])
        A[ii[upd]] = tr[upd]
        cc[ii[upd]] = nxt_run(tr[upd] + A_THR)
        act[ii[~upd]] = False
        if it > 10000: raise RuntimeError('no convergence')
    c[idx] = cc
    return c


def summarise(tc, b, death, c):
    copied = death > c; expo = np.minimum(death, c) - tc
    return np.array([b.sum(), (b * expo).sum(), (b * copied).sum(), len(b), expo.sum(), copied.sum(),
                     (b * (c > T1) * np.isfinite(c)).sum()])


out = {'variants': ['create', 'strict', 'relatime'], 'columns': ['bytes', 'b_expo_s', 'b_copied', 'n', 'expo_s', 'n_copied', 'b_sel_after_T1'],
       'per_fs': {}}
tot = {}
for fs, lab in LAB.items():
    L = pd.read_parquet(os.path.join(cache, f'{fs}_lifecycles.parquet'), columns=['tc', 'T_hi', 'status', 'bytes'])
    Rd = pd.read_parquet(os.path.join(cache, f'{fs}_reads.parquet'))
    R = RUNS[lab][0]; win = R[(R >= T0) & (R < T1)]
    cut = min(T1 - A_THR - 6 * H, win.max() - A_THR)
    m = (L.tc.to_numpy() <= cut)
    tc = L.tc.to_numpy()[m]; b = L.bytes.to_numpy()[m]
    death = np.where((L.status == 'censored').to_numpy()[m], np.inf, (L.tc + L.T_hi).to_numpy()[m])
    newid = np.full(len(L), -1, dtype=np.int64); newid[np.flatnonzero(m)] = np.arange(m.sum())
    lid_all = newid[Rd.lid.to_numpy()]; keep = lid_all >= 0
    rl = {'strict': (lid_all[keep], Rd.t.to_numpy()[keep])}
    rk = relatime_filter(*rl['strict']); rl['relatime'] = (rl['strict'][0][rk], rl['strict'][1][rk])
    del L, Rd
    res = {}
    sched = {'logged': [lambda x, R=R: np.where(np.searchsorted(R, x) < len(R), R[np.minimum(np.searchsorted(R, x), len(R) - 1)], np.inf)]}
    for p, name in ((6 * H, 'p6'), (H, 'p1')):
        sched[name] = [lambda x, p=p, ph=ph: T0 + ph + np.ceil((x - T0 - ph) / p) * p for ph in np.arange(NPH) * p / NPH]
    for v in ('create', 'strict', 'relatime'):
        if v == 'create':
            lid_r = np.zeros(0, dtype=np.int64); t_r = np.zeros(0); starts = np.full(len(tc), -1); has = np.zeros(len(tc), dtype=bool)
        else:
            lid_r, t_r = rl[v]
            first = np.r_[True, lid_r[1:] != lid_r[:-1]] if len(lid_r) else np.zeros(0, dtype=bool)
            starts = np.full(len(tc), -1, dtype=np.int64); starts[lid_r[first]] = np.flatnonzero(first)
            has = starts >= 0
        for sn, fns in sched.items():
            acc = np.zeros(7)
            for f in fns:
                acc += summarise(tc, b, death, select(tc, f, lid_r, t_r, starts, has))
            res[f'{v}_{sn}'] = (acc / len(fns)).tolist()
            tot.setdefault(f'{v}_{sn}', np.zeros(7)); tot[f'{v}_{sn}'] += acc / len(fns)
    out['per_fs'][lab] = {'files': int(len(tc)), 'files_with_reads': int(np.unique(rl['strict'][0]).size),
                          'reads_strict': int(len(rl['strict'][0])), 'reads_relatime': int(len(rl['relatime'][0])), 'sums': res}
    r = res
    print(lab, 'Vlog create/strict/rel h', [round(r[f'{v}_logged'][1] / r[f'{v}_logged'][0] / H, 4) for v in out['variants']],
          'p6/p1 by vol', [round((r[f'{v}_p6'][1] / r[f'{v}_p1'][1]), 4) for v in out['variants']], f'{time.time() - t_start:.0f}s', flush=True)

out['pooled'] = {k: v.tolist() for k, v in tot.items()}
s = {}
for v in out['variants']:
    T = {sn: tot[f'{v}_{sn}'] for sn in ('logged', 'p6', 'p1')}
    s[v] = {'V_logged_h_bytes': T['logged'][1] / T['logged'][0] / H, 'V_logged_h_count': T['logged'][4] / T['logged'][3] / H,
            'V_p6_h_bytes': T['p6'][1] / T['p6'][0] / H, 'V_p1_h_bytes': T['p1'][1] / T['p1'][0] / H,
            'reduction_p6_p1_bytes': T['p6'][1] / T['p1'][1], 'reduction_p6_p1_count': T['p6'][4] / T['p1'][4],
            'added_writes_pct_bytes': 100 * (T['p1'][2] / T['p6'][2] - 1), 'added_writes_pct_count': 100 * (T['p1'][5] / T['p6'][5] - 1),
            'copied_frac_logged_bytes': T['logged'][2] / T['logged'][0],
            'b_sel_after_T1_frac_logged': T['logged'][6] / T['logged'][0]}
out['summary'] = s
for v in s: print(v, {k: round(x, 4) for k, x in s[v].items()})
json.dump(out, open(outp, 'w'), indent=1)
print('done', f'{time.time() - t_start:.0f}s')
