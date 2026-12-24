"""e19: time from selection to protection, from the DMF library-server logs (unregistered; internal review).

Inputs: the aggregates written on the DMF host by aggregate.py (one row per kind, file system, minute of the first
tape-copy start, minutes to the first and to the last successful copy, number of copy groups, objects, bytes). The
facility keeps three copies: tape copy 1 (t1a), tape copy 2 (t1b) and the ZeroWatt repository (vgN_j0x).

Per file copy, the selection time is the last logged policy run of its file system at or before the first copy
started (policy log, UTC). D1 = selection to the end of the first copy; D3 = selection to the end of the
third copy, when the file is protected as the facility intends. Reported by volume and by count, per file system and
pooled, for W1 (6-hour runs, August 28 to September 26) and W3 (4-hour runs, October 21 to November 19), by the
time of selection. Interval: bootstrap over days of selection (400 replicates, seed 19).

Exposure to the third copy: V3 = V + C * E[D3], with V and C the replay values (e12 for W1, e15 for W3). This
ignores deletions during D3, so V3 is an upper bound. The reduction by the change, with protection at the third copy:
R3 = (V_cf + C_cf * E[D3 | 6-hour runs]) / (V_act + C_act * E[D3 | 4-hour runs]), with the 6-hour delay from W1.

usage: python3 analyse.py AGG_W1 AGG_W3 OUT_JSON OUT_CSV
"""
import json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'e17_a3_blocks'))
from common import runs_with_counts   # noqa: E402

H, DAY = 3600.0, 86400.0
PL = 'data/policy_log'
RUNS = runs_with_counts([f'{PL}/policy_log.txt', f'{PL}/policy_log_20260930_20261221.txt'], 0.0)   # released policy logs are UTC
LAB = {'A': 'A', 'B': 'B', 'C': 'C', 'D': 'D', 'E': 'E', 'F': 'F', 'G': 'G', 'H': 'H', 'I': 'I'}
WIN = {'W1': (pd.Timestamp('2026-08-28').timestamp(), pd.Timestamp('2026-09-27').timestamp()),
       'W3': (pd.Timestamp('2026-10-21').timestamp(), pd.Timestamp('2026-11-20').timestamp())}
POOL = {'W1': list('ABCDEFGHI'), 'W3': list('ADEFGHI')}


def load(path, w):
    A = pd.read_csv(path, sep='\t')
    tot = {'objects_all': int(A.objects.sum()), 'TB_all': float(A.bytes.sum() / 1e12),
           'TB_packs': float(A.bytes[A.kind == 'pack'].sum() / 1e12)}
    F = A[A.kind == 'file'].copy()
    F['fs'] = F['mount'].astype(str).str.replace('/gpfs/', '', regex=False).str.upper()
    F = F[F.fs.isin(list(LAB))].copy(); F['lab'] = F.fs.map(LAB)
    F['t_start'] = F.start_min * 60.0 + 59.0           # end of the minute in which the first copy started
    F['t_sel'] = np.nan
    for fs, g in F.groupby('fs'):
        r = RUNS[fs][0]; k = np.searchsorted(r, g.t_start.to_numpy(), side='right') - 1
        F.loc[g.index, 't_sel'] = np.where(k >= 0, r[np.maximum(k, 0)], np.nan)
    F = F[(F.t_sel >= WIN[w][0]) & (F.t_sel < WIN[w][1])].copy()
    F['day'] = ((F.t_sel - WIN[w][0]) // DAY).astype(int)
    F['q_h'] = (F.t_start - F.t_sel) / H
    F['d1_h'] = F.q_h + F.min_to_first / 60.0; F['d3_h'] = F.q_h + F.min_to_last / 60.0
    return F, tot


def wq(x, w, q):
    o = np.argsort(x, kind='mergesort'); c = np.cumsum(w[o]); c = c / c[-1]
    return float(x[o][min(np.searchsorted(c, q), len(x) - 1)])


def summ(F):
    C = F[F.ngroups == 3]; out = {'objects': int(F.objects.sum()), 'TB': float(F.bytes.sum() / 1e12),
                                  'share_three_copies_bytes': float(C.bytes.sum() / F.bytes.sum()),
                                  'share_three_copies_count': float(C.objects.sum() / F.objects.sum())}
    for wn, wcol in (('bytes', 'bytes'), ('count', 'objects')):
        w = C[wcol].to_numpy().astype(float)
        for d in ('d1_h', 'd3_h', 'q_h'):
            x = C[d].to_numpy()
            out[f'{d}_{wn}'] = {'mean': float(np.average(x, weights=w)), 'p50': wq(x, w, 0.5), 'p95': wq(x, w, 0.95),
                                'p99': wq(x, w, 0.99), 'max': float(x.max())}
    return out


def boot_mean(F, col, wcol, reps=400, seed=19):
    C = F[F.ngroups == 3]; days = np.sort(C.day.unique()); nd = len(days)
    s = C.groupby('day').apply(lambda g: pd.Series({'xw': (g[col] * g[wcol]).sum(), 'w': g[wcol].sum()}))
    s = s.reindex(days).fillna(0.0); rng = np.random.default_rng(seed); out = []
    for _ in range(reps):
        m = rng.multinomial(nd, np.full(nd, 1 / nd)); out.append((s.xw.to_numpy() * m).sum() / (s.w.to_numpy() * m).sum())
    return [float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))], np.array(out)


if __name__ == '__main__':
    agg1, agg3, out_json, out_csv = sys.argv[1:5]
    res = {}; rows = []; F = {}
    for w, p in (('W1', agg1), ('W3', agg3)):
        if p == '-': continue
        F[w], tot = load(p, w); res[w] = {'totals_all_file_systems': tot, 'per_fs': {}, 'pooled': {}}
        for lab, g in F[w].groupby('lab'):
            res[w]['per_fs'][lab] = summ(g)
        P = F[w][F[w].lab.isin(POOL[w])]
        res[w]['pooled'] = summ(P)
        ci, _ = boot_mean(P, 'd3_h', 'bytes'); res[w]['pooled']['d3_h_bytes']['mean_ci95_days'] = ci
        for unit, s in list(res[w]['per_fs'].items()) + [('pooled', res[w]['pooled'])]:
            rows.append([w, unit, s['objects'], s['TB'], s['share_three_copies_bytes'], s['d1_h_bytes']['mean'],
                         s['d3_h_bytes']['mean'], s['d3_h_bytes']['p95'], s['d3_h_bytes']['max'], s['d3_h_count']['mean']])
    if 'W1' in F and 'W3' in F:
        e15 = json.load(open(os.path.join(HERE, '..', 'e15_interval_change_eval', 'results_eval', 'outcomes.json')))['units']['pooled']['bytes']
        D6, D4 = res['W1']['pooled']['d3_h_bytes']['mean'], res['W3']['pooled']['d3_h_bytes']['mean']
        V_act, V_cf, C_act, C_cf = e15['V_act_h'], e15['V_cf_h'], e15['C_act'], e15['C_cf']
        res['change'] = {'R_selection': V_cf / V_act, 'R_third_copy': (V_cf + C_cf * D6) / (V_act + C_act * D4),
                         'V_act_h': V_act, 'V_cf_h': V_cf, 'D3_6h_runs_h': D6, 'D3_4h_runs_h': D4,
                         'V3_act_h': V_act + C_act * D4, 'V3_cf_h': V_cf + C_cf * D6}
        _, b1 = boot_mean(F['W1'][F['W1'].lab.isin(POOL['W1'])], 'd3_h', 'bytes', seed=191)
        _, b3 = boot_mean(F['W3'][F['W3'].lab.isin(POOL['W3'])], 'd3_h', 'bytes', seed=193)
        r = (V_cf + C_cf * b1) / (V_act + C_act * b3)
        res['change']['R_third_copy_ci95_delay_only'] = [float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))]
    json.dump(res, open(out_json, 'w'), indent=1, default=float)
    T = pd.DataFrame(rows, columns=['window', 'unit', 'objects', 'TB', 'share_3_copies_bytes', 'D1_mean_h_bytes',
                                    'D3_mean_h_bytes', 'D3_p95_h_bytes', 'D3_max_h', 'D3_mean_h_count'])
    T.to_csv(out_csv, index=False)
    print(T.round(3).to_string(index=False)); print(json.dumps(res.get('change', {}), indent=1))
