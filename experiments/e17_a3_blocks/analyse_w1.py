"""e17 on the completed first month (W1, August 28 to September 26, 2026), file systems A to I.

Reproduces, from the e10 lifecycles: the pooled exposure reduction from hourly runs and the added archive
writes (e10/pooled.py --tag nine, seed 11) and the e12 mean wait of due data. Then:
  A3 test     mean wait / E[P^2]/(2E[P]) by volume and by count, per file system and pooled
  load test   Spearman correlations of the next interval with records submitted and bytes created
  bootstrap   400 replicates; tree-only (the pooled.py draws), tree x day, tree x 3-day circular blocks
  tail        volume-weighted percentiles of the delay from creation to selection of copied data, and of
              the unprotected volume over time, for the logged runs and for hourly runs (60 phases)

usage: python3 analyse_w1.py OUT_JSON CACHE_DIR [--reps 400]
"""
import argparse, glob, json, os, sys, time
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'e10_multi_fs')); sys.path.insert(0, HERE)
import pipeline as pl      # noqa: E402
from common import H, DAY, A_THR, runs_with_counts, day_weights_iid, day_weights_block, wpct, vt_minutes, load_test  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('cache'); ap.add_argument('--reps', type=int, default=400)
a = ap.parse_args(); t_start = time.time()
RES = os.environ.get('E10_RES', os.path.join(HERE, '..', 'e10_multi_fs', 'results_completed'))
LOG = 'data/policy_log/policy_log.txt'
T0 = pd.Timestamp('2026-08-28').timestamp(); T1 = pd.Timestamp('2026-09-27').timestamp(); ND = 30
LAB = {'A': 'A', 'B': 'B', 'C': 'C', 'D': 'D', 'E': 'E', 'F': 'F', 'G': 'G', 'H': 'H', 'I': 'I'}
RUNS = runs_with_counts([LOG])                    # anonymised log: labels, UTC (as e12)

# ---- lifecycles in the pooled.py order (sorted glob, three file systems excluded) ----
parts = []; fsl = []
for f in sorted(glob.glob(os.path.join(RES, '*_lifecycles.parquet'))):
    fs = os.path.basename(f).split('_')[0]
    if fs not in LAB: continue
    L = pd.read_parquet(f, columns=['tc', 'T_hi', 'status', 'bytes', 'prefix'])
    L['fs'] = np.int16(len(fsl)); fsl.append(fs); parts.append(L)
L = pd.concat(parts, ignore_index=True); del parts
cens = (L.status == 'censored').to_numpy(); E = (~cens).astype(float); b_all = L.bytes.to_numpy()
cl = L.fs.to_numpy().astype(np.uint64) << np.uint64(48) ^ L.prefix.to_numpy()
pid = np.unique(cl, return_inverse=True)[1].ravel(); NP = int(pid.max() + 1); del cl
day = np.clip(((L.tc.to_numpy() - T0) // DAY).astype(np.int64), 0, ND - 1)
fsx = L.fs.to_numpy(); tc_all = L.tc.to_numpy(); Thi = L.T_hi.to_numpy()
del L
kh = pl.KM(Thi, E)
print(f'loaded {len(b_all)} lifecycles, {NP} clusters, {time.time() - t_start:.0f}s', flush=True)


def costs(S):
    C6, V6 = pl.CV(S, A_THR, 6 * H); C1, V1 = pl.CV(S, A_THR, H)
    return np.array([V6 / V1, 100 * (C1 / C6 - 1)])


one = np.ones(len(b_all))
point = {'bytes': costs(kh.S(b_all)).tolist(), 'count': costs(kh.S(one)).tolist()}
pub = json.load(open(os.path.join(RES, 'pooled_nine.json')))
check = {wn: {'Vratio_1h': [point[wn][0], pub[wn]['Vratio_1h']], 'Cinc_1h_pct': [point[wn][1], pub[wn]['Cinc_1h_pct']]} for wn in point}
print('point check', check, flush=True)

# ---- replay against logged and hourly runs, per file system; cells = (cluster, day) ----
cells, cell_all = np.unique(pid * ND + day, return_inverse=True); cell_all = cell_all.ravel(); NC = len(cells)
cell_p = cells // ND; cell_d = cells % ND; del cells
CW = np.zeros((6, NC))          # sums: b, n, b*wait, wait, b*EW, EW   (included files, logged runs)
per_fs = {}; delay_parts = []; vt_log = None; vt_hour = None
cut_min = np.inf; delays_h = []
for k, fs in enumerate(fsl):
    lab = LAB[fs]; R = RUNS[lab][0]; win = R[(R >= T0) & (R < T1)]; Pw = np.diff(win)
    EW = float((Pw ** 2).mean() / (2 * Pw.mean()))
    cut = min(T1 - A_THR - 6 * H, win.max() - A_THR); cut_min = min(cut_min, cut)    # e12 birth cutoff
    m = (fsx == k) & (tc_all <= cut)
    tc = tc_all[m]; b = b_all[m]; c_ = cell_all[m]
    death = np.where(cens[m], np.inf, tc + Thi[m]); due = tc + A_THR
    j = np.searchsorted(R, due, side='left'); c = R[j]; wait = c - due
    copied = death > c; end = np.minimum(death, c)
    for i, x in enumerate((b, np.ones_like(b), b * wait, wait, b * EW, np.full_like(b, EW))):
        CW[i] += np.bincount(c_, x, NC)
    per_fs[lab] = {'runs': int(len(win)), 'EW_h': EW / H, 'mean_P_h': float(Pw.mean() / H),
                   'wait_ratio_bytes': float((b * wait).sum() / (b.sum() * EW)), 'wait_ratio_count': float(wait.mean() / EW),
                   'load': load_test(*RUNS[lab], tc_all[fsx == k], b_all[fsx == k], T0, T1)}
    delay_parts.append((((c - tc) / H)[copied], b[copied]))
    print(lab, per_fs[lab]['wait_ratio_bytes'], per_fs[lab]['load']['records_vs_next_interval']['rho'], f'{time.time() - t_start:.0f}s', flush=True)
    per_fs[lab]['_arrays'] = (tc, b, death)
NMIN = int((T1 - T0) // 60); hist_h = np.zeros(3601)          # hourly runs: wait 0 to 3600 s
for lab, d in per_fs.items():
    tc, b, death = d.pop('_arrays')
    R = RUNS[lab][0]; due = tc + A_THR; c = R[np.searchsorted(R, due, side='left')]
    v = vt_minutes(tc, np.minimum(death, c), b, T0, NMIN); vt_log = v if vt_log is None else vt_log + v
    hv = 0
    for phi in np.arange(60) * 60.0:
        Rs = np.arange(T0 - 3 * H + phi, T1 + 3 * H, H); c = Rs[np.searchsorted(Rs, due, side='left')]
        hv = hv + vt_minutes(tc, np.minimum(death, c), b, T0, NMIN) / 60
        cp = death > c; hist_h += np.bincount(np.round(c[cp] - due[cp]).astype(np.int64), b[cp] / 60, 3601)[:3601]
    vt_hour = hv if vt_hour is None else vt_hour + hv
x = np.concatenate([p[0] for p in delay_parts]); w = np.concatenate([p[1] for p in delay_parts]); del delay_parts
QS = [0.5, 0.95, 0.99]
tail = {'logged': {'delay_h_p50_p95_p99_max': wpct(x, w, QS)}}
tail['hourly'] = {'delay_h_p50_p95_p99_max': wpct((A_THR + np.arange(3601)) / H, hist_h, QS)}; del x, w
s0 = int(DAY // 60); s1 = int((cut_min - T0) // 60)          # minutes with complete births: day 2 to the earliest cutoff
for nm, v in (('logged', vt_log), ('hourly', vt_hour)):
    vv = v[s0:s1] / 1e12
    tail[nm].update({'unprotected_TB_mean': float(vv.mean()), 'unprotected_TB_p95': float(np.percentile(vv, 95)),
                     'unprotected_TB_max': float(vv.max()), 'minutes': int(len(vv))})
print('tail', tail, flush=True)


def wait_ratio(S):            # pooled mean wait over expected, from cell sums (bytes, count)
    return np.array([S[2] / S[4], S[3] / S[5]])


point_wait = wait_ratio(CW.sum(1)).tolist()
e12 = json.load(open(os.environ.get('E12_JSON', os.path.join(HERE, '..', 'e12_trace_replay', 'e12_replay_all_completed.json'))))['units']['pooled']['phase']
check['wait_h_bytes'] = [float(CW[2].sum() / CW[0].sum() / H), e12['wait_h_bytes']]
check['wait_expected_h_bytes'] = [float(CW[4].sum() / CW[0].sum() / H), e12['wait_h_expected_A3_bytes']]
print('wait check', check['wait_h_bytes'], check['wait_expected_h_bytes'], flush=True)

# ---- bootstrap ----
rt = np.random.default_rng(11); rd = np.random.default_rng(1101); r3 = np.random.default_rng(1103)
reps = {d: [] for d in ('tree', 'tree_day', 'tree_3day')}
for r in range(a.reps):
    mt = rt.multinomial(NP, np.full(NP, 1 / NP)).astype(float)
    for dname, dw in (('tree', np.ones(ND)), ('tree_day', day_weights_iid(rd, ND)), ('tree_3day', day_weights_block(r3, ND, 3))):
        wv = mt[pid] * dw[day]
        cb = costs(kh.S(wv * b_all)); cc = costs(kh.S(wv))
        wr = wait_ratio(CW @ (mt[cell_p] * dw[cell_d]))
        reps[dname].append(np.r_[cb, cc, wr])
    if r % 20 == 0:
        print('rep', r, f'{time.time() - t_start:.0f}s', flush=True)
reps = {k: np.array(v) for k, v in reps.items()}
np.savez(os.path.join(a.cache, 'w1_reps.npz'), **reps)
KEYS = ['Vratio_1h_bytes', 'Cinc_1h_pct_bytes', 'Vratio_1h_count', 'Cinc_1h_pct_count', 'wait_ratio_bytes', 'wait_ratio_count']
pt = point['bytes'] + point['count'] + point_wait
ci = {d: {k: [float(np.percentile(reps[d][:, j], 2.5)), float(np.percentile(reps[d][:, j], 97.5))] for j, k in enumerate(KEYS)} for d in reps}
check['tree_ci_vs_published'] = {wn: {k: [ci['tree'][f'{k}_{wn}'], pub[wn]['ci95'][k]] for k in ('Vratio_1h', 'Cinc_1h_pct')} for wn in ('bytes', 'count')}
out = {'window': 'W1 2026-08-28 to 2026-09-26, completed (31-day lookback)', 'file_systems': [LAB[f] for f in fsl],
       'clusters': NP, 'days': ND, 'reps': a.reps, 'seeds': {'tree': 11, 'day': 1101, 'block3': 1103},
       'point': dict(zip(KEYS, pt)), 'ci95': ci, 'per_fs': per_fs, 'tail': tail, 'checks': check,
       'elapsed_s': round(time.time() - t_start, 1)}
json.dump(out, open(a.out, 'w'), indent=1, default=float)
print(json.dumps({'point': out['point'], 'ci95': ci, 'checks': check}, indent=1, default=float))
