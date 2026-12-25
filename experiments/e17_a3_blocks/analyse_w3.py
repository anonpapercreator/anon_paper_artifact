"""e17 on W3 (October 21 to November 19, 2026, after the change to 4-hour runs), file systems A to I.

Reproduces the e15 outcomes (evaluate.py: replay against the logged runs, O1; replay against equally spaced
runs at the W1 mean interval, 72 phases, O2; the model with the W3 curves at the W3 intervals, O3) from the
lifecycles saved by build_w3.py, and the first e15 tree-only bootstrap replicates (seed 15). Then:
  A3 test     mean wait / E[P^2]/(2E[P]) by volume and by count, per file system and pooled (A, D to I)
  load test   Spearman correlations of the next interval with records submitted and bytes created
  bootstrap   400 replicates paired with the e15 tree draws: tree x day, tree x 3-day circular blocks
  tail        delay from creation to selection of copied data, and unprotected volume over time

usage: python3 analyse_w3.py OUT_JSON CACHE_DIR [--reps 400]
"""
import argparse, json, os, sys, time
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
E15 = os.path.join(HERE, '..', 'e15_interval_change_eval')
sys.path.insert(0, os.path.join(HERE, '..', 'e10_multi_fs')); sys.path.insert(0, os.path.join(HERE, '..', 'e13_lifecycle_classes'))
sys.path.insert(0, E15); sys.path.insert(0, HERE)
import pipeline as P       # noqa: E402
from predict import model, W1  # noqa: E402   (the model code of the registered predictions)
from common import H, DAY, A_THR, runs_with_counts, day_weights_iid, day_weights_block, wpct, vt_minutes, load_test  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('cache'); ap.add_argument('--reps', type=int, default=400)
a = ap.parse_args(); t_start = time.time()
T0 = pd.Timestamp('2026-10-21').timestamp(); T1 = pd.Timestamp('2026-11-20').timestamp(); ND = 30; NPHASE = 72
PL = 'data/policy_log'
RUNS = runs_with_counts([f'{PL}/policy_log.txt', f'{PL}/policy_log_20260930_20261221.txt'])   # released logs are UTC
FS = [('A', 'A'), ('D', 'D'), ('E', 'E'), ('F', 'F'), ('G', 'G'), ('H', 'H'), ('I', 'I'),
      ('B', 'B'), ('C', 'C')]
PRIMARY = ['A', 'D', 'E', 'F', 'G', 'H', 'I']
pred = json.load(open(os.path.join(E15, 'predictions_amended.json')))['per_fs']
rd = np.random.default_rng(1501); r3 = np.random.default_rng(1503)
DW = {'tree_day': np.array([day_weights_iid(rd, ND) for _ in range(a.reps)]),
      'tree_3day': np.array([day_weights_block(r3, ND, 3) for _ in range(a.reps)])}


def six(cell, NC, b, copied, u):
    return np.vstack([np.bincount(cell, b, NC), np.bincount(cell, b * copied, NC), np.bincount(cell, b * u, NC),
                      np.bincount(cell, None, NC).astype(float), np.bincount(cell, copied.astype(float), NC),
                      np.bincount(cell, u, NC)])


def fr(x):
    return np.array([x[1] / x[0], x[2] / x[0] / H, x[4] / x[3], x[5] / x[3] / H])


NMIN = int((T1 - T0) // 60); vt_log = 0; dl = []; cut_min = np.inf
per_fs = {}; checks = {}; store = {}
for lab, fs in FS:
    t1 = time.time()
    L = pd.read_parquet(os.path.join(a.cache, f'{lab}_w3_lifecycles.parquet'))
    R, Rn = RUNS[fs]
    p_pre = pred[lab]['p_pre_h'] * H if lab in pred else float(np.diff(R[(R >= W1[0]) & (R < W1[1])]).mean())
    win = R[(R >= T0) & (R < T1)]; P_win = np.diff(win); EW = float((P_win ** 2).mean() / (2 * P_win.mean()))
    pid_all = pd.factorize(L.prefix, sort=True)[0].astype(np.int64); NP = int(pid_all.max() + 1)
    b_all = L.bytes.to_numpy().astype(float); cens_all = (L.status == 'censored').to_numpy()
    tc_all = L.tc.to_numpy(); day_all = np.clip(((tc_all - T0) // DAY).astype(np.int64), 0, ND - 1)
    cut = min(T1 - A_THR - 6.5 * H, win.max() - A_THR); inc = tc_all <= cut
    if lab in PRIMARY: cut_min = min(cut_min, cut)
    tc = tc_all[inc]; b = b_all[inc]
    death = np.where(cens_all[inc], np.inf, tc + L.T_hi.to_numpy()[inc]); due = tc + A_THR
    cells, cell = np.unique(pid_all[inc] * ND + day_all[inc], return_inverse=True); cell = cell.ravel(); NC = len(cells)
    cp_, cd_ = cells // ND, cells % ND

    def replay(Rs):
        k = np.searchsorted(Rs, due, side='left'); c = Rs[k]
        assert k.min() >= 1 and c.max() <= T1
        return c, death > c

    c, copied = replay(R); wait = c - due
    S_act = six(cell, NC, b, copied, np.minimum(death, c) - tc)
    S_wait = np.vstack([np.bincount(cell, b * wait, NC), np.bincount(cell, wait, NC), np.bincount(cell, b * EW, NC),
                        np.bincount(cell, None, NC) * EW])
    S_cf = 0
    for phi in np.arange(NPHASE) * p_pre / NPHASE:
        cc, cpc = replay(np.arange(T0 - 3 * p_pre + phi, T1 + 3 * p_pre, p_pre))
        S_cf = S_cf + six(cell, NC, b, cpc, np.minimum(death, cc) - tc)
    S_cf = S_cf / NPHASE
    if lab in PRIMARY:
        vt_log = vt_log + vt_minutes(tc, np.minimum(death, c), b, T0, NMIN); dl.append((((c - tc) / H)[copied], b[copied]))
    kh = P.KM(L.T_hi.to_numpy(), (~cens_all).astype(float)); del L

    def mod(wf):
        Cb, Vb = model(kh.S(wf * b_all), P_win); Cc, Vc = model(kh.S(wf), P_win)
        return np.array([Cb, Vb, Cc, Vc])

    pm = mod(np.ones(len(b_all)))
    pub = json.load(open(os.path.join(E15, os.environ.get('E15_EVAL', 'results_eval'), f'{lab}_outcomes.json')))
    K4 = ['C_bytes', 'V_h_bytes', 'C_count', 'V_h_count']
    checks[lab] = {'act': [fr(S_act.sum(1)).tolist(), [pub['act'][k] for k in K4]],
                   'cf': [fr(S_cf.sum(1)).tolist(), [pub['cf'][k] for k in K4]],
                   'model': [pm.tolist(), [pub['model_W3'][k] for k in K4]]}
    # tree-only: the e15 draws (seed 15, one generator per file system); check the first replicates exactly
    Z = np.load(os.path.join(E15, os.environ.get('E15_EVAL', 'results_eval'), f'{lab}_reps.npz'))
    rng = np.random.default_rng(15); trees = []
    for r in range(max(a.reps, 10)):
        trees.append(rng.multinomial(NP, np.full(NP, 1 / NP)).astype(float))
    trees = np.array(trees, dtype=np.float32)
    dev_act = max(float(np.max(np.abs(S_act @ trees[r][cp_] - Z['act'][r]) / np.abs(Z['act'][r]))) for r in range(10))
    dev_mod = max(float(np.max(np.abs(mod(trees[r].astype(float)[pid_all]) - Z['mod'][r]))) for r in range(2))
    checks[lab]['tree_reps_max_rel_dev_act'] = dev_act; checks[lab]['tree_reps_max_abs_dev_model'] = dev_mod
    st = {'tree': {'act': Z['act'], 'cf': Z['cf'], 'mod': Z['mod'], 'wait': np.array([S_wait @ trees[r][cp_] for r in range(a.reps)])}}
    for dn, dwm in DW.items():
        A_, C_, M_, W_ = [], [], [], []
        for r in range(a.reps):
            t = trees[r].astype(float); wc = t[cp_] * dwm[r][cd_]
            A_.append(S_act @ wc); C_.append(S_cf @ wc); W_.append(S_wait @ wc); M_.append(mod(t[pid_all] * dwm[r][day_all]))
        st[dn] = {'act': np.array(A_), 'cf': np.array(C_), 'mod': np.array(M_), 'wait': np.array(W_)}
    store[lab] = st
    store[lab]['point'] = {'act': S_act.sum(1), 'cf': S_cf.sum(1), 'mod': pm, 'wait': S_wait.sum(1)}
    sw = S_wait.sum(1)
    per_fs[lab] = {'runs': int(len(win)), 'EW_h': EW / H, 'mean_P_h': float(P_win.mean() / H), 'p_pre_h': p_pre / H,
                   'wait_ratio_bytes': float(sw[0] / sw[2]), 'wait_ratio_count': float(sw[1] / sw[3]),
                   'load': load_test(R, Rn, tc_all, b_all, T0, T1)}
    print(lab, json.dumps(checks[lab]), per_fs[lab]['wait_ratio_bytes'], f'{time.time() - t1:.0f}s', flush=True)
    del kh, b_all, tc_all, pid_all, day_all, cens_all, trees


def metrics(units, dn, r=None):
    """e15 pooled metrics (evaluate.pool) plus the pooled wait ratio; r=None gives the point values."""
    g = (lambda u, k: store[u]['point'][k]) if r is None else (lambda u, k: store[u][dn][k][r])
    act = sum(g(u, 'act') for u in units); cf = sum(g(u, 'cf') for u in units); wt = sum(g(u, 'wait') for u in units)
    M = np.array([g(u, 'mod') for u in units]); wb = np.array([g(u, 'act')[0] for u in units]); wc = np.array([g(u, 'act')[3] for u in units])
    Mp = np.array([(M[:, 0] * wb).sum() / wb.sum(), (M[:, 1] * wb).sum() / wb.sum(), (M[:, 2] * wc).sum() / wc.sum(), (M[:, 3] * wc).sum() / wc.sum()])
    A_, C_ = fr(act), fr(cf); o = []
    for jC, jV, jw in ((0, 1, 0), (2, 3, 1)):
        o += [C_[jV] / A_[jV], 100 * (A_[jC] / C_[jC] - 1), A_[jV] / Mp[jV], A_[jC] / Mp[jC], wt[jw] / wt[jw + 2]]
    return np.array(o)


KEYS = [f'{k}_{wn}' for wn in ('bytes', 'count') for k in ('R_real', 'dC_real_pct', 'V_act_over_model', 'C_act_over_model', 'wait_ratio')]
res = {}
for unit, ls in [('pooled', PRIMARY)] + [(l, [l]) for l, _ in FS]:
    pt = metrics(ls, None)
    reps = {dn: np.array([metrics(ls, dn, r) for r in range(a.reps)]) for dn in ('tree', 'tree_day', 'tree_3day')}
    res[unit] = {'point': dict(zip(KEYS, pt.tolist())),
                 'ci95': {dn: {k: [float(np.percentile(v[:, j], 2.5)), float(np.percentile(v[:, j], 97.5))] for j, k in enumerate(KEYS)} for dn, v in reps.items()}}
    if unit == 'pooled':
        np.savez(os.path.join(a.cache, 'w3_pooled_reps.npz'), **reps)
pubp = json.load(open(os.path.join(E15, os.environ.get('E15_EVAL', 'results_eval'), 'outcomes.json')))['units']['pooled']
checks['pooled_tree_ci_vs_e15'] = {wn: {k: [res['pooled']['ci95']['tree'][f'{k}_{wn}'], pubp[wn][f'{k}_ci95']]
                                        for k in ('R_real', 'dC_real_pct', 'V_act_over_model', 'C_act_over_model')} for wn in ('bytes', 'count')}
x = np.concatenate([p[0] for p in dl]); w = np.concatenate([p[1] for p in dl])
vv = vt_log[int(DAY // 60):int((cut_min - T0) // 60)] / 1e12
tail = {'logged_A_D_to_I': {'delay_h_p50_p95_p99_max': wpct(x, w, [0.5, 0.95, 0.99]), 'unprotected_TB_mean': float(vv.mean()),
                            'unprotected_TB_p95': float(np.percentile(vv, 95)), 'unprotected_TB_max': float(vv.max()), 'minutes': int(len(vv))}}
out = {'window': 'W3 2026-10-21 to 2026-11-19 (31-day lookback)', 'primary': PRIMARY, 'reps': a.reps,
       'seeds': {'tree': 15, 'day': 1501, 'block3': 1503}, 'units': res, 'per_fs': per_fs, 'tail': tail, 'checks': checks,
       'elapsed_s': round(time.time() - t_start, 1)}
json.dump(out, open(a.out, 'w'), indent=1, default=float)
print(json.dumps({'pooled': res['pooled'], 'tail': tail, 'checks_pooled': checks['pooled_tree_ci_vs_e15']}, indent=1, default=float))
