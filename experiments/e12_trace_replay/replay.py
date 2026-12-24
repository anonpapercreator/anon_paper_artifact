"""E12: trace replay of the migration policy on the recorded lifecycles of file system A (A).

For each file created in the window, the copy time is the first policy run at or after
creation + a. The file is copied if it still exists at that run. It is unprotected from creation
until min(deletion, copy). No survival estimate is used: every included file's copy time lies
inside the audit window, so its outcome is observed. Assumptions left: A2 (lifetimes independent
of the policy), A4 (protected at selection), A5 (age from creation), A6 (copied at most once).

Schedules
  ACT   actual run times of file system A from the anonymised policy log (UTC)
  SYN6  equally spaced runs every 6 h, 72 phase offsets (5 min apart)
  SYN1  equally spaced runs every 1 h, 60 phase offsets (1 min apart)
Model predictions use the e08 Kaplan-Meier survival curves (paper_numbers.py functions).
ACT is compared with the model for i.i.d. intervals, C = rho E[G(a+P)-G(a)]/E[P] (Section III-C).
Phase check (A3): U = (copy - due)/interval for ACT; under A3, U ~ Uniform(0,1).
Bootstrap: 400 multinomial resamples of depth-2 directory trees (clusters), seed 12, paired
between replay and model.

usage: replay.py LIFECYCLES_P_PARQUET POLICY_LOG OUT_JSON
"""
import sys, re, json
import numpy as np, pandas as pd

LIFE, PLOG, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
T0 = pd.Timestamp('2026-08-28').timestamp(); T1 = pd.Timestamp('2026-09-27').timestamp()
h = 3600.0; m = 60.0; A_THR = 30 * m
CUT = T1 - A_THR - 10 * h          # births after CUT are excluded in every schedule (copy time unobserved)
B = 400; SEED = 12

# ---------------- lifecycles ----------------
L = pd.read_parquet(LIFE, columns=['tc', 'td', 'tlast', 'tnext', 'status', 'T_hi', 'T_lo', 'bytes', 'prefix'])
pid_all = L.prefix.astype('category').cat.codes.to_numpy(); NP = pid_all.max() + 1
b_all = L.bytes.to_numpy().astype(float)
E_all = (L.status != 'censored').to_numpy().astype(float)
T_hi_all = L.T_hi.to_numpy(); T_lo_all = L.T_lo.to_numpy()

inc = (L.tc.to_numpy() < CUT)
tc = L.tc.to_numpy()[inc]; b = b_all[inc]; pid = pid_all[inc]; st = L.status.to_numpy()[inc]
death_hi = np.where(st == 'censored', np.inf, tc + T_hi_all[inc])   # reuse: upper end of interval
death_lo = np.where(st == 'censored', np.inf, tc + T_lo_all[inc])   # reuse: lower end of interval
n_inc = int(inc.sum())

# ---------------- policy runs of file system A ----------------
runs = []
for l in open(PLOG):
    mt = re.search(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d+ .*?[Pp]olicy \'?([A-Za-z0-9]+)_migrate_policy\'? submitted (\d+|no) records', l)
    if mt:
        if mt.group(2).upper() == 'A': runs.append(mt.group(1))
        continue
    m2 = re.search(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d+ .*"policy_name":"([A-Za-z0-9]+)_migrate_policy".*No records submitted', l)
    if m2 and m2.group(2).upper() == 'A': runs.append(m2.group(1))
R_act = np.unique(((pd.to_datetime(pd.Series(runs)) - pd.Timestamp('1970-01-01')) / pd.Timedelta(seconds=1)).to_numpy())   # log is UTC
win = R_act[(R_act >= T0) & (R_act < T1)]
P_win = np.diff(win)

def replay(R, death):
    """Return (copied indicator, unprotected seconds, copy time, previous run time)."""
    due = tc + A_THR
    k = np.searchsorted(R, due, side='left')
    assert k.max() < len(R)
    c = R[k]
    assert c.max() <= T1, 'a copy time falls outside the audit window'
    copied = death > c
    u = np.minimum(death, c) - tc
    return copied, u, c, R[k - 1]

def per_prefix(copied, u):
    """Per-cluster sums: bytes, copied bytes, byte-seconds unprotected, files, copied files, file-seconds."""
    return np.vstack([np.bincount(pid, b, NP), np.bincount(pid, b * copied, NP), np.bincount(pid, b * u, NP),
                      np.bincount(pid, None, NP).astype(float), np.bincount(pid, copied.astype(float), NP),
                      np.bincount(pid, u, NP)])

def summarise(agg, w=None):
    s = agg.sum(axis=1) if w is None else agg @ w
    return {'C_bytes': s[1] / s[0], 'V_h_bytes': s[2] / s[0] / h, 'C_count': s[4] / s[3], 'V_h_count': s[5] / s[3] / h}

def syn(p, offsets, death):
    acc = 0
    for phi in offsets:
        R = np.arange(T0 - 2 * p + phi, T1 + 2 * p, p)
        cp, u, _, _ = replay(R, death)
        acc = acc + per_prefix(cp, u)
    return acc / len(offsets)

sched = {}
for bound, death in (('hi', death_hi), ('lo', death_lo)):
    cp, u, c, rprev = replay(R_act, death)
    sched[('ACT', bound)] = per_prefix(cp, u)
    if bound == 'hi':
        U = (c - (tc + A_THR)) / (c - rprev); Wh = (c - (tc + A_THR)) / h
    sched[('SYN6', bound)] = syn(6 * h, np.arange(0, 6 * h, 5 * m), death)
    sched[('SYN1', bound)] = syn(1 * h, np.arange(0, 1 * h, 1 * m), death)

# ---------------- model (e08 functions, all window-born files) ----------------
HOR = 29 * 86400; grid = np.linspace(0, HOR, 29 * 24 * 60 + 1); dx = grid[1] - grid[0]
def prep(TT):
    ut, g = np.unique(TT, return_inverse=True); gi = np.searchsorted(ut, grid, side='right') - 1; return g, len(ut), gi
PH = prep(T_hi_all); PL = prep(T_lo_all)
def S_grid(w, pp=PH):
    g, ng, gi = pp
    wd = np.bincount(g, w * E_all, ng); wa = np.bincount(g, w, ng)
    ar = w.sum() - np.r_[0, np.cumsum(wa)[:-1]]
    S = np.cumprod(1 - np.divide(wd, ar, out=np.zeros_like(wd), where=ar > 0))
    return np.where(gi >= 0, S[np.maximum(gi, 0)], 1.0)
def GH(S):
    G = np.r_[0, np.cumsum((S[1:] + S[:-1]) / 2 * dx)]; H = np.r_[0, np.cumsum((G[1:] + G[:-1]) / 2 * dx)]; return G, H
def model(S, a, P):
    """C/rho and V/rho (h) for intervals P (array of i.i.d. interval values, or one value)."""
    G, H = GH(S); P = np.atleast_1d(P).astype(float)
    C = (np.interp(a + P, grid, G) - np.interp(a, grid, G)).mean() / P.mean()
    V = (np.interp(a + P, grid, H) - np.interp(a, grid, H)).mean() / P.mean() / h
    return C, V
MOD = {'ACT': P_win, 'SYN6': 6 * h, 'SYN1': 1 * h}

def mod_all(wc, wb, pp=PH):
    Sc, Sb = S_grid(wc, pp), S_grid(wb, pp)
    out = {}
    for k, P in MOD.items():
        Cb, Vb = model(Sb, A_THR, P); Cc, Vc = model(Sc, A_THR, P)
        out[k] = {'C_bytes': Cb, 'V_h_bytes': Vb, 'C_count': Cc, 'V_h_count': Vc}
    return out

ones = np.ones(len(L))
point = {'replay': {f'{s}_{bd}': summarise(sched[(s, bd)]) for (s, bd) in sched},
         'model': {f'{k}_hi': v for k, v in mod_all(ones, b_all).items()} | {f'{k}_lo': v for k, v in mod_all(ones, b_all, PL).items()}}

# ---------------- phase check (A3), point estimates ----------------
dec = np.minimum((U * 10).astype(int), 9)
EP = P_win.mean(); EP2 = (P_win ** 2).mean()
phase = {'U_mean_bytes': float((U * b).sum() / b.sum()), 'U_mean_count': float(U.mean()),
         'U_decile_share_bytes': (np.bincount(dec, b, 10) / b.sum()).tolist(),
         'U_decile_share_count': (np.bincount(dec, None, 10) / len(U)).tolist(),
         'wait_h_mean_bytes': float((Wh * b).sum() / b.sum()), 'wait_h_mean_count': float(Wh.mean()),
         'wait_h_expected_A3': float(EP2 / (2 * EP) / h),
         'runs_in_window': int(len(win)), 'mean_interval_h': float(EP / h), 'max_interval_h': float(P_win.max() / h)}
phase_pp = np.vstack([np.bincount(pid, U * b, NP), np.bincount(pid, U, NP), np.bincount(pid, Wh * b, NP), np.bincount(pid, Wh, NP)]
                     + [np.bincount(pid, b * (dec == j), NP) for j in range(10)] + [np.bincount(pid, (dec == j).astype(float), NP) for j in range(10)])

# ---------------- paired cluster bootstrap ----------------
rng = np.random.default_rng(SEED)
keys = ['C_bytes', 'V_h_bytes', 'C_count', 'V_h_count']
boot = {'replay': [], 'model': [], 'phase': []}
for r in range(B):
    mm = rng.multinomial(NP, np.full(NP, 1 / NP)).astype(float)
    boot['replay'].append({f'{s}_hi': summarise(sched[(s, 'hi')], mm) for s in MOD})
    w = mm[pid_all]
    boot['model'].append({f'{k}_hi': v for k, v in mod_all(w, w * b_all).items()})
    ps = phase_pp @ mm; cnt = sched[('ACT', 'hi')][3] @ mm; byt = sched[('ACT', 'hi')][0] @ mm
    boot['phase'].append({'U_mean_bytes': ps[0] / byt, 'U_mean_count': ps[1] / cnt,
                          'wait_h_mean_bytes': ps[2] / byt, 'wait_h_mean_count': ps[3] / cnt,
                          'U_dec_bytes_max_dev': np.abs(ps[4:14] / byt - 0.1).max(),
                          'U_dec_count_max_dev': np.abs(ps[14:24] / cnt - 0.1).max()})

def ci(x): return [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))]
res = {'n_files_replayed': n_inc, 'n_files_window': int(len(L)),
       'bytes_TB_replayed': float(b.sum() / 1e12), 'birth_cutoff_utc': str(pd.Timestamp(CUT, unit='s')),
       'point': point, 'phase': phase, 'ratios': {}, 'ci': {}}
for s in MOD:
    for k in keys:
        rv = np.array([x[f'{s}_hi'][k] for x in boot['replay']]); mv = np.array([x[f'{s}_hi'][k] for x in boot['model']])
        res['ci'][f'replay_{s}_{k}'] = ci(rv); res['ci'][f'model_{s}_{k}'] = ci(mv)
        res['ratios'][f'replay_over_model_{s}_{k}'] = {'point': point['replay'][f'{s}_hi'][k] / point['model'][f'{s}_hi'][k], 'ci': ci(rv / mv)}
for wn in ('bytes', 'count'):
    for num, den in (('SYN6', 'SYN1'), ('ACT', 'SYN1')):
        rr = np.array([x[f'{num}_hi'][f'V_h_{wn}'] / x[f'{den}_hi'][f'V_h_{wn}'] for x in boot['replay']])
        mr = np.array([x[f'{num}_hi'][f'V_h_{wn}'] / x[f'{den}_hi'][f'V_h_{wn}'] for x in boot['model']])
        cr = np.array([x[f'{den}_hi'][f'C_{wn}'] / x[f'{num}_hi'][f'C_{wn}'] - 1 for x in boot['replay']])
        res['ratios'][f'exposure_reduction_{num}_vs_{den}_{wn}'] = {
            'replay': point['replay'][f'{num}_hi'][f'V_h_{wn}'] / point['replay'][f'{den}_hi'][f'V_h_{wn}'], 'replay_ci': ci(rr),
            'model': point['model'][f'{num}_hi'][f'V_h_{wn}'] / point['model'][f'{den}_hi'][f'V_h_{wn}'], 'model_ci': ci(mr),
            'added_writes_replay': point['replay'][f'{den}_hi'][f'C_{wn}'] / point['replay'][f'{num}_hi'][f'C_{wn}'] - 1, 'added_writes_replay_ci': ci(cr)}
for k in boot['phase'][0]:
    res['ci'][f'phase_{k}'] = ci([x[k] for x in boot['phase']])
json.dump(res, open(OUT, 'w'), indent=1, default=float)
print(json.dumps(res, indent=1, default=lambda x: round(float(x), 5)))
