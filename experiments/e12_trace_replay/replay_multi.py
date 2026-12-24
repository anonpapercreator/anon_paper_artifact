"""E12: trace replay of the migration policy on the recorded lifecycles of file systems A to I.

For each file created in the window, the copy time is the first policy run at or after
creation + a (a = 30 min). The file is copied if it still exists at that run. It is unprotected
from creation until min(deletion, copy). Births are cut off so that every copy time lies inside
the audit window; each included file's outcome is then observed, and no survival estimate is
used. Assumptions left: A2 (lifetimes independent of the policy), A4 (protected at selection),
A5 (age from creation), A6 (copied at most once).

Schedules, per file system
  ACT   actual run times from the anonymised policy log (UTC)
  SYN6  equally spaced runs every 6 h, 72 phase offsets 5 min apart
  SYN1  equally spaced runs every 1 h, 60 phase offsets 1 min apart
Model: Kaplan-Meier survival curve of each file system (e08/e10 estimator, all window-born
lifecycles); ACT uses the i.i.d.-interval form of Section III-C with that file system's measured
intervals. Pooled model = per-file-system model weighted by the replayed bytes (or files).
Phase check (A3): U = (copy - due) / (run interval containing the due time); A3 gives E[U] = 1/2
and mean wait E[P^2]/(2E[P]).
Bootstrap: one multinomial resample of all (file system, directory tree) clusters per replicate,
as in e10/pooled.py; replay and model are paired. 400 replicates, seed 12.

usage: replay_multi.py POLICY_LOG OUT_JSON LABEL=LIFECYCLES.parquet [LABEL=... ...]
"""
import sys, re, json, time
import numpy as np, pandas as pd

t_start = time.time()
PLOG, OUT = sys.argv[1], sys.argv[2]
SPECS = [s.split('=', 1) for s in sys.argv[3:]]
T0 = pd.Timestamp('2026-08-28').timestamp(); T1 = pd.Timestamp('2026-09-27').timestamp()
h = 3600.0; m = 60.0; A_THR = 30 * m
B = int(__import__('os').environ.get('E12_REPS', 400)); SEED = 12
HOR = 29 * 86400; GRID = np.linspace(0, HOR, 29 * 24 * 60 + 1); DX = GRID[1] - GRID[0]
SCHED = ('ACT', 'SYN6', 'SYN1')

# ---------------- policy runs ----------------
runs = {}
for l in open(PLOG):
    mt = re.search(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d+ .*?[Pp]olicy \'?([A-Za-z0-9]+)_migrate_policy\'? submitted (\d+|no) records', l)
    if not mt:
        mt = re.search(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d+ .*"policy_name":"([A-Za-z0-9]+)_migrate_policy".*No records submitted', l)
    if mt: runs.setdefault(mt.group(2).upper(), []).append(mt.group(1))
def epoch(v): return ((pd.to_datetime(pd.Series(v)) - pd.Timestamp('1970-01-01')) / pd.Timedelta(seconds=1)).to_numpy()
runs = {k: np.unique(epoch(v)) for k, v in runs.items()}

# ---------------- model helpers (e08 estimator) ----------------
class KM:
    def __init__(self, T, E):
        ut, g = np.unique(T, return_inverse=True)
        self.E = E; self.g = g.astype(np.int32).ravel(); self.ng = len(ut)
        self.gi = np.searchsorted(ut, GRID, side='right') - 1
    def S(self, w):
        wd = np.bincount(self.g, w * self.E, self.ng); wa = np.bincount(self.g, w, self.ng)
        ar = w.sum() - np.r_[0, np.cumsum(wa)[:-1]]
        S = np.cumprod(1 - np.divide(wd, ar, out=np.zeros_like(wd), where=ar > 0))
        return np.where(self.gi >= 0, S[np.maximum(self.gi, 0)], 1.0)
def model(S, P):
    G = np.r_[0, np.cumsum((S[1:] + S[:-1]) / 2 * DX)]; H = np.r_[0, np.cumsum((G[1:] + G[:-1]) / 2 * DX)]
    P = np.atleast_1d(P).astype(float)
    C = (np.interp(A_THR + P, GRID, G) - np.interp(A_THR, GRID, G)).mean() / P.mean()
    V = (np.interp(A_THR + P, GRID, H) - np.interp(A_THR, GRID, H)).mean() / P.mean() / h
    return C, V

# ---------------- per file system ----------------
FS = []; offset = 0
for label, path in SPECS:
    L = pd.read_parquet(path, columns=['tc', 'status', 'T_hi', 'T_lo', 'bytes', 'prefix'])
    n_all = len(L)
    pid_all = (pd.factorize(L.prefix, sort=True)[0]).astype(np.int64); NPf = int(pid_all.max() + 1)
    b_all = L.bytes.to_numpy().astype(float); st_all = L.status.astype(str).to_numpy()
    E_all = (st_all != 'censored').astype(float)
    R = runs[label]; win = R[(R >= T0) & (R < T1)]; P_win = np.diff(win)
    assert R.min() < T0 - 12 * h, f'{label}: no run well before the window'
    cut = min(T1 - A_THR - 6 * h, win.max() - A_THR)          # every included file is due by the last run in the window
    tc_all = L.tc.to_numpy(); inc = tc_all <= cut
    tc = tc_all[inc]; b = b_all[inc]; pid = pid_all[inc]; st = st_all[inc]
    d_hi = np.where(st == 'censored', np.inf, tc + L.T_hi.to_numpy()[inc])
    d_lo = np.where(st == 'censored', np.inf, tc + L.T_lo.to_numpy()[inc])
    due = tc + A_THR

    def replay(Rs, death):
        k = np.searchsorted(Rs, due, side='left'); c = Rs[k]
        assert c.max() <= T1 and k.min() >= 1
        copied = death > c
        return copied, np.minimum(death, c) - tc, c, Rs[k - 1]
    def agg(copied, u):
        return np.vstack([np.bincount(pid, b, NPf), np.bincount(pid, b * copied, NPf), np.bincount(pid, b * u, NPf),
                          np.bincount(pid, None, NPf).astype(float), np.bincount(pid, copied.astype(float), NPf),
                          np.bincount(pid, u, NPf)])
    def syn(p, offs, death):
        acc = 0
        for phi in offs:
            cp, u, _, _ = replay(np.arange(T0 - 3 * p + phi, T1 + 3 * p, p), death); acc = acc + agg(cp, u)
        return acc / len(offs)
    rep = {}
    for bd, death in (('hi', d_hi), ('lo', d_lo)):
        cp, u, c, rp = replay(R, death); rep[('ACT', bd)] = agg(cp, u)
        if bd == 'hi':
            U = (c - due) / (c - rp); Wh = (c - due) / h
            ph = np.vstack([np.bincount(pid, U * b, NPf), np.bincount(pid, U, NPf),
                            np.bincount(pid, Wh * b, NPf), np.bincount(pid, Wh, NPf)])
            dec = np.minimum((U * 10).astype(int), 9)
            dec_b = np.bincount(dec, b, 10) / b.sum(); dec_c = np.bincount(dec, None, 10) / len(U)
        rep[('SYN6', bd)] = syn(6 * h, np.arange(0, 6 * h, 5 * m), death)
        rep[('SYN1', bd)] = syn(1 * h, np.arange(0, 1 * h, 1 * m), death)
    kh = KM(L.T_hi.to_numpy(), E_all); kl = KM(L.T_lo.to_numpy(), E_all)
    Pm = {'ACT': P_win, 'SYN6': 6 * h, 'SYN1': 1 * h}
    def mod(km, wc, wb):
        Sc, Sb = km.S(wc), km.S(wb); o = {}
        for s, P in Pm.items():
            Cb, Vb = model(Sb, P); Cc, Vc = model(Sc, P); o[s] = (Cb, Vb, Cc, Vc)
        return o
    one = np.ones(n_all)
    FS.append(dict(label=label, n_all=n_all, n_inc=int(inc.sum()), TB_inc=float(b.sum() / 1e12), cut=float(cut),
                   NP=NPf, off=offset, pid_all=pid_all.astype(np.int32), b_all=b_all, kh=kh, rep=rep, ph=ph,
                   dec_b=dec_b.tolist(), dec_c=dec_c.tolist(), P_win=P_win, mod_hi=mod(kh, one, b_all), mod_lo=mod(kl, one, b_all),
                   runs_in_window=int(len(win)), mean_P_h=float(P_win.mean() / h), max_P_h=float(P_win.max() / h),
                   EW_h=float((P_win ** 2).mean() / (2 * P_win.mean()) / h)))
    offset += NPf
    del L, kl
    print(f'{label}: {n_all} lifecycles, {inc.sum()} replayed, {len(win)} runs, {time.time() - t_start:.0f}s', flush=True)
NPtot = offset

# ---------------- summaries ----------------
def sums(f, s, bd, w=None):
    A = f['rep'][(s, bd)]; return A.sum(axis=1) if w is None else A @ w
def fr(x):   # replay fractions from the six sums
    return np.array([x[1] / x[0], x[2] / x[0] / h, x[4] / x[3], x[5] / x[3] / h])
KEYS = ['C_bytes', 'V_h_bytes', 'C_count', 'V_h_count']
def pooled_model(mods, wts):
    """mods: list of (Cb, Vb, Cc, Vc); wts: list of (bytes, files) replayed. Weighted means."""
    mb = np.array([x[0] for x in wts]); mc = np.array([x[1] for x in wts]); M = np.array(mods)
    return np.array([(M[:, 0] * mb).sum() / mb.sum(), (M[:, 1] * mb).sum() / mb.sum(),
                     (M[:, 2] * mc).sum() / mc.sum(), (M[:, 3] * mc).sum() / mc.sum()])

def evaluate(w_global=None):
    """Return dict[(unit, schedule, kind)] -> 4-vector, for each file system and pooled; plus phase."""
    out = {}; pool_rep = {s: 0 for s in SCHED}; pool_mods = {s: [] for s in SCHED}; wts = []; pph = 0; pew = [0.0, 0.0]
    for f in FS:
        w = None if w_global is None else w_global[f['off']:f['off'] + f['NP']]
        if w is None: mods = f['mod_hi']
        else:
            wf = w[f['pid_all']]; mods = {}
            Sc, Sb = f['kh'].S(wf), f['kh'].S(wf * f['b_all'])
            for s, P in (('ACT', f['P_win']), ('SYN6', 6 * h), ('SYN1', 1 * h)):
                Cb, Vb = model(Sb, P); Cc, Vc = model(Sc, P); mods[s] = (Cb, Vb, Cc, Vc)
        for s in SCHED:
            x = sums(f, s, 'hi', w); out[(f['label'], s, 'replay')] = fr(x); out[(f['label'], s, 'model')] = np.array(mods[s])
            pool_rep[s] = pool_rep[s] + x; pool_mods[s].append(mods[s])
        xa = sums(f, 'ACT', 'hi', w); wts.append((xa[0], xa[3]))
        p = f['ph'].sum(axis=1) if w is None else f['ph'] @ w
        out[(f['label'], 'phase')] = np.array([p[0] / xa[0], p[1] / xa[3], p[2] / xa[0], p[3] / xa[3]])
        pph = pph + p; pew[0] += f['EW_h'] * xa[0]; pew[1] += f['EW_h'] * xa[3]
    for s in SCHED:
        out[('pooled', s, 'replay')] = fr(pool_rep[s]); out[('pooled', s, 'model')] = pooled_model(pool_mods[s], wts)
    tb = sum(x[0] for x in wts); tc_ = sum(x[1] for x in wts)
    out[('pooled', 'phase')] = np.array([pph[0] / tb, pph[1] / tc_, pph[2] / tb, pph[3] / tc_])
    out[('pooled', 'EW')] = np.array([pew[0] / tb, pew[1] / tc_])
    return out

point = evaluate()
units = [f['label'] for f in FS] + ['pooled']
rng = np.random.default_rng(SEED); boots = []
for r in range(B):
    mm = rng.multinomial(NPtot, np.full(NPtot, 1 / NPtot)).astype(float)
    boots.append(evaluate(mm))
    if (r + 1) % 50 == 0: print(f'rep {r + 1}/{B} {time.time() - t_start:.0f}s', flush=True)

def ci(a): return [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))]
res = {'reps': B, 'seed': SEED, 'a_s': A_THR, 'units': {}}
for u in units:
    d = {}
    for s in SCHED:
        rp, md = point[(u, s, 'replay')], point[(u, s, 'model')]
        d[s] = {k: {'replay': float(rp[j]), 'model': float(md[j]), 'ratio': float(rp[j] / md[j]),
                    'ratio_ci': ci([b[(u, s, 'replay')][j] / b[(u, s, 'model')][j] for b in boots]),
                    'replay_ci': ci([b[(u, s, 'replay')][j] for b in boots])} for j, k in enumerate(KEYS)}
    for num in ('ACT', 'SYN6'):
        for j, wn in ((1, 'bytes'), (3, 'count')):
            jc = j - 1
            d[f'reduction_{num}_vs_SYN1_{wn}'] = {
                'replay': float(point[(u, num, 'replay')][j] / point[(u, 'SYN1', 'replay')][j]),
                'replay_ci': ci([b[(u, num, 'replay')][j] / b[(u, 'SYN1', 'replay')][j] for b in boots]),
                'model': float(point[(u, num, 'model')][j] / point[(u, 'SYN1', 'model')][j]),
                'model_ci': ci([b[(u, num, 'model')][j] / b[(u, 'SYN1', 'model')][j] for b in boots]),
                'added_writes_replay': float(point[(u, 'SYN1', 'replay')][jc] / point[(u, num, 'replay')][jc] - 1),
                'added_writes_replay_ci': ci([b[(u, 'SYN1', 'replay')][jc] / b[(u, num, 'replay')][jc] - 1 for b in boots]),
                'added_writes_model': float(point[(u, 'SYN1', 'model')][jc] / point[(u, num, 'model')][jc] - 1)}
    ph = point[(u, 'phase')]
    d['phase'] = {'U_mean_bytes': float(ph[0]), 'U_mean_bytes_ci': ci([b[(u, 'phase')][0] for b in boots]),
                  'U_mean_count': float(ph[1]), 'U_mean_count_ci': ci([b[(u, 'phase')][1] for b in boots]),
                  'wait_h_bytes': float(ph[2]), 'wait_h_bytes_ci': ci([b[(u, 'phase')][2] for b in boots]),
                  'wait_h_count': float(ph[3]), 'wait_h_count_ci': ci([b[(u, 'phase')][3] for b in boots])}
    if u != 'pooled':
        f = next(x for x in FS if x['label'] == u)
        d['phase'].update({'wait_h_expected_A3': f['EW_h'], 'decile_share_bytes': f['dec_b'], 'decile_share_count': f['dec_c']})
        d['info'] = {'lifecycles': f['n_all'], 'replayed': f['n_inc'], 'TB_replayed': f['TB_inc'],
                     'birth_cutoff_utc': str(pd.Timestamp(f['cut'], unit='s')), 'clusters': f['NP'],
                     'runs_in_window': f['runs_in_window'], 'mean_interval_h': f['mean_P_h'], 'max_interval_h': f['max_P_h']}
        lo = {s: {k: float(v) for k, v in zip(KEYS, fr(sums(f, s, 'lo')))} for s in SCHED}
        lom = {s: {k: float(v) for k, v in zip(KEYS, f['mod_lo'][s])} for s in SCHED}
        d['lower_reuse_bound'] = {'replay': lo, 'model': lom}
    else:
        d['phase'].update({'wait_h_expected_A3_bytes': float(point[('pooled', 'EW')][0]), 'wait_h_expected_A3_count': float(point[('pooled', 'EW')][1])})
        d['info'] = {'replayed': int(sum(f['n_inc'] for f in FS)), 'TB_replayed': float(sum(f['TB_inc'] for f in FS)),
                     'lifecycles': int(sum(f['n_all'] for f in FS)), 'clusters': NPtot}
    res['units'][u] = d
res['elapsed_s'] = round(time.time() - t_start, 1)
json.dump(res, open(OUT, 'w'), indent=1)
print('done', res['elapsed_s'])
