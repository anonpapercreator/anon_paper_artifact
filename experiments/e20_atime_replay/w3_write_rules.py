"""e20 step 6: the change to 4-hour runs (W3, October 21 to November 19, 2026) replayed with protection only after a
file's first or last close after writing. Lifecycles, runs, birth cutoff, counterfactual (W1 mean interval of each
file system, 72 phases) and pooling are those of e15/evaluate.py; rule `create` must reproduce its registered replay.

Per file system: sums of bytes, copied bytes and byte-seconds unprotected for the logged runs (act) and the
counterfactual (cf), for the rules create, write1 (first close after writing) and write (last close).
Pooled over A and D to I: realized reduction R = V_cf / V_act, and the same with the measured mean time from selection
to the first completed copy added by (A4): 0.216 h for 6-hour runs (W1) and 0.189 h for 4-hour runs (W3), e19.

usage: python3 w3_write_rules.py OUT_JSON
"""
import json, os, sys, time
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(EXP, 'e10_multi_fs')); sys.path.insert(0, os.path.join(EXP, 'e13_lifecycle_classes'))
sys.path.insert(0, os.path.join(EXP, 'e15_interval_change_eval'))
import pipeline as P          # noqa: E402
import classes as C13         # noqa: E402
from predict import runs_from_logs, A_THR, H   # noqa: E402

T0 = pd.Timestamp('2026-10-21').timestamp(); T1 = pd.Timestamp('2026-11-20').timestamp()
P.T0, P.T1 = T0, T1
NPHASE = 72; D = 'RAW_EXTRACTS/w3'; PL = 'data/policy_log'
LOGS = [f'{PL}/policy_log.txt', f'{PL}/policy_log_20260930_20261221.txt']
PRE = json.load(open(os.path.join(EXP, 'e15_interval_change_eval', 'predictions_amended.json')))['per_fs']
E19 = json.load(open(os.path.join(EXP, 'e19_protection_delay', 'results', 'e19.json')))
T_6H = E19['W1']['pooled']['d1_h_bytes']['mean']; T_4H = E19['W3']['pooled']['d1_h_bytes']['mean']
FS = [('A', 'A', 'A'), ('D', 'D', 'D'), ('E', 'E', 'E'), ('F', 'F', 'F'),
      ('G', 'G', 'G'), ('H', 'H', 'H'), ('I', 'I', 'I')]
REG = json.load(open(os.path.join(EXP, 'e15_interval_change_eval', 'results_eval', 'outcomes.json')))['units']
out = {'per_fs': {}}; tot = {}; t_start = time.time()
for lab, fs, d in FS:
    R = runs_from_logs(LOGS, fs); p_pre = PRE[lab]['p_pre_h'] * H
    win = R[(R >= T0) & (R < T1)]
    A, dropped, nfiles, nrec = C13.load(os.path.join(D, d))
    rc = A['ev'] == 4; w = (A['ev'] == 1)
    W = pd.DataFrame({'key': A['key'][w & ~rc], 't': A['t'][w & ~rc]}).sort_values('t', kind='mergesort')
    L = P.lifecycles({k: A.pop(k)[~rc] for k in ('t', 'key', 'ev', 'size', 'nlink', 'prefix')}); del A
    end = np.where(L.status == 'death', L.td, np.where(L.status == 'reuse', L.tnext, np.inf))
    Ls = pd.DataFrame({'key': L.key.to_numpy(), 'tc': L.tc.to_numpy(), 'end': end, 'lid': np.arange(len(L))}).sort_values('tc', kind='mergesort')
    J = pd.merge_asof(W, Ls, left_on='t', right_on='tc', by='key', direction='backward', allow_exact_matches=True)
    J = J[J.lid.notna() & (J.t <= J.end)]; lid = J.lid.astype(np.int64).to_numpy()
    tw = L.tc.to_numpy().copy(); np.maximum.at(tw, lid, J.t.to_numpy())
    tw1 = np.full(len(L), np.inf); np.minimum.at(tw1, lid, J.t.to_numpy()); tw1 = np.where(np.isfinite(tw1), tw1, L.tc.to_numpy())
    del W, J, Ls
    cut = min(T1 - A_THR - 6.5 * H, win.max() - A_THR)
    tc_all = L.tc.to_numpy(); inc = tc_all <= cut
    tc = tc_all[inc]; b = L.bytes.to_numpy().astype(float)[inc]
    death = np.where(L.status.astype(str).to_numpy()[inc] == 'censored', np.inf, tc + L.T_hi.to_numpy()[inc])
    twi, tw1i = tw[inc], tw1[inc]; del L

    def replay(Rs, due):
        k = np.searchsorted(Rs, due, side='left'); c = np.where(k < len(Rs), Rs[np.minimum(k, len(Rs) - 1)], np.inf)
        copied = death > c; u = np.minimum(death, c) - tc
        return np.array([b.sum(), (b * copied).sum(), (b * u).sum(), float(np.isinf(c).sum())])

    res = {}
    for rule, due in (('create', tc + A_THR), ('write1', np.maximum(tc + A_THR, tw1i)), ('write', np.maximum(tc + A_THR, twi))):
        act = replay(R, due)
        cf = sum(replay(np.arange(T0 - 3 * p_pre + phi, T1 + 30 * p_pre, p_pre), due) for phi in np.arange(NPHASE) * p_pre / NPHASE) / NPHASE
        res[rule] = {'act': act.tolist(), 'cf': cf.tolist()}
        for k, v in (('act', act), ('cf', cf)):
            tot.setdefault((rule, k), np.zeros(4)); tot[(rule, k)] += v
    Rc = res['create']['cf'][2] / res['create']['act'][2]
    out['per_fs'][lab] = {'sums': res, 'R_create': Rc, 'R_create_registered': REG[lab]['bytes']['R_real'],
                          'R_write1': res['write1']['cf'][2] / res['write1']['act'][2], 'R_write': res['write']['cf'][2] / res['write']['act'][2]}
    print(lab, {k: round(v, 4) for k, v in out['per_fs'][lab].items() if k != 'sums'}, f'{time.time() - t_start:.0f}s', flush=True)

pooled = {}
for rule in ('create', 'write1', 'write'):
    a, c = tot[(rule, 'act')], tot[(rule, 'cf')]
    Va, Vc = a[2] / a[0] / H, c[2] / c[0] / H; Ca, Cc = a[1] / a[0], c[1] / c[0]
    pooled[rule] = {'V_act_h': Va, 'V_cf_h': Vc, 'R': Vc / Va, 'dC_pct': 100 * (Ca / Cc - 1),
                    'R_first_copy': (Vc + Cc * T_6H) / (Va + Ca * T_4H), 'files_never_selected_act': a[3]}
out['pooled'] = pooled; out['T_6h'] = T_6H; out['T_4h'] = T_4H
out['registered_pooled_R'] = json.load(open(os.path.join(EXP, 'e15_interval_change_eval', 'results_eval', 'outcomes.json')))['units'].get('pooled', {}).get('bytes', {}).get('R_real')
print(json.dumps(pooled, indent=1)); json.dump(out, open(sys.argv[1], 'w'), indent=1)
print('done', f'{time.time() - t_start:.0f}s')
