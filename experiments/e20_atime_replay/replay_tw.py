"""e20 step 4: replay of the first month (W1, A to I) in which a run protects a file only after its last write.

DMF's copy of a selected file fails if the file changes before the copy (0x80C1000E, e19); the file is then copied
at a later run. Rule `write`: a run at time r protects a file if r >= tc + a, the file is alive at r, and r >= tw,
the time of its last close after writing (build_tw.py). Rule `write1` uses the first close after writing instead (a file rewritten after a completed copy keeps that copy,
as in (A6)); the two rules bound the effect. Rule `create` is the e12/e17 replay (r >= tc + a only).
Schedules: logged runs, and synthetic runs every 6 h, 4 h and 1 h at 12 phases each. Births up to the e12 cutoff.

Check against the library-server logs: at the logged runs, the share of copied bytes (create rule) whose last write
falls after their selecting run; e19 measured that 6.9% of selected bytes had no completed copy of the selected version.

usage: python3 replay_tw.py CACHE OUT_JSON
"""
import json, os, sys, time
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'e17_a3_blocks'))
from common import H, DAY, A_THR, runs_with_counts   # noqa: E402

T0 = pd.Timestamp('2026-08-28').timestamp(); T1 = pd.Timestamp('2026-09-27').timestamp()
LOG = 'data/policy_log/policy_log.txt'
RES = os.environ.get('E10_RES', os.path.join(HERE, '..', 'e10_multi_fs', 'results_completed'))
LAB = {'A': 'A', 'B': 'B', 'C': 'C', 'D': 'D', 'E': 'E', 'F': 'F', 'G': 'G', 'H': 'H', 'I': 'I'}
NPH = 12
cache, outp = sys.argv[1], sys.argv[2]
RUNS = runs_with_counts([LOG]); t_start = time.time()


def logged(R):
    def f(x):
        j = np.searchsorted(R, x)
        return np.where(j < len(R), R[np.minimum(j, len(R) - 1)], np.inf)
    return f


def synth(p, ph):
    return lambda x: T0 + ph + np.ceil((x - T0 - ph) / p) * p


def summ(tc, b, death, c):
    copied = death > c; expo = np.minimum(death, c) - tc
    return np.array([b.sum(), (b * expo).sum(), (b * copied).sum(), len(b), expo.sum(), copied.sum()])


out = {'columns': ['bytes', 'b_expo_s', 'b_copied', 'n', 'expo_s', 'n_copied'], 'per_fs': {}}
tot = {}
for fs, lab in LAB.items():
    L = pd.read_parquet(os.path.join(RES, f'{fs}_lifecycles.parquet'), columns=['tc', 'T_hi', 'status', 'bytes'])
    TW = pd.read_parquet(os.path.join(cache, f'{fs}_tw.parquet')); tw_all = TW.tw.to_numpy(); tw1_all = TW.tw1.to_numpy(); del TW
    R = RUNS[lab][0]; win = R[(R >= T0) & (R < T1)]
    cut = min(T1 - A_THR - 6 * H, win.max() - A_THR)
    m = L.tc.to_numpy() <= cut
    tc = L.tc.to_numpy()[m]; b = L.bytes.to_numpy()[m]; tw = tw_all[m]; tw1 = tw1_all[m]
    death = np.where((L.status == 'censored').to_numpy()[m], np.inf, (L.tc + L.T_hi).to_numpy()[m])
    del L
    sched = {'logged': [logged(R)]}
    for p, nm in ((6 * H, 'p6'), (4 * H, 'p4'), (H, 'p1')):
        sched[nm] = [synth(p, ph) for ph in np.arange(NPH) * p / NPH]
    res = {}
    for sn, fns in sched.items():
        for rule in ('create', 'write1', 'write'):
            acc = np.zeros(6)
            for f in fns:
                due = tc + A_THR if rule == 'create' else np.maximum(tc + A_THR, tw if rule == 'write' else tw1)
                acc += summ(tc, b, death, f(due))
            res[f'{rule}_{sn}'] = (acc / len(fns)).tolist()
            tot.setdefault(f'{rule}_{sn}', np.zeros(6)); tot[f'{rule}_{sn}'] += acc / len(fns)
    c0 = logged(R)(tc + A_THR); cop = death > c0
    late = cop & (tw > c0); late1 = cop & (tw1 > c0)
    chk = {'share_copied_bytes_first_close_after_selection': float(b[late1].sum() / b[cop].sum()),'share_copied_bytes_written_after_selection': float(b[late].sum() / b[cop].sum()),
           'share_copied_files_written_after_selection': float(late.sum() / cop.sum()),
           'mean_h_last_write_after_selection_bytes': float(((tw - c0)[late] * b[late]).sum() / b[late].sum() / H) if late.any() else 0.0}
    out['per_fs'][lab] = {'files': int(len(tc)), 'sums': res, 'check': chk}
    print(lab, {k: round(v, 4) for k, v in chk.items()},
          'Vlog h create/write', round(res['create_logged'][1] / res['create_logged'][0] / H, 3), round(res['write_logged'][1] / res['write_logged'][0] / H, 3),
          'p6/p1 create/write', round(res['create_p6'][1] / res['create_p1'][1], 3), round(res['write_p6'][1] / res['write_p1'][1], 3),
          f'{time.time() - t_start:.0f}s', flush=True)
    out['per_fs'][lab]['_late'] = (float(b[late].sum()), float(b[cop].sum()), float(b[late1].sum()))

s = {}
for rule in ('create', 'write1', 'write'):
    T = {sn: tot[f'{rule}_{sn}'] for sn in ('logged', 'p6', 'p4', 'p1')}
    s[rule] = {'V_logged_h_bytes': T['logged'][1] / T['logged'][0] / H, 'V_logged_h_count': T['logged'][4] / T['logged'][3] / H,
               'V_p6_h_bytes': T['p6'][1] / T['p6'][0] / H, 'V_p4_h_bytes': T['p4'][1] / T['p4'][0] / H, 'V_p1_h_bytes': T['p1'][1] / T['p1'][0] / H,
               'reduction_p6_p1_bytes': T['p6'][1] / T['p1'][1], 'reduction_p6_p1_count': T['p6'][4] / T['p1'][4],
               'reduction_p6_p4_bytes': T['p6'][1] / T['p4'][1],
               'added_writes_pct_bytes': 100 * (T['p1'][2] / T['p6'][2] - 1), 'added_writes_pct_count': 100 * (T['p1'][5] / T['p6'][5] - 1),
               'C_p6_bytes': T['p6'][2] / T['p6'][0], 'C_p1_bytes': T['p1'][2] / T['p1'][0],
               'TB_per_h': T['p6'][0] / 1e12 / (30 * 24)}
late = sum(v['_late'][0] for v in out['per_fs'].values()); cop = sum(v['_late'][1] for v in out['per_fs'].values())
s['check_pooled_share_copied_bytes_written_after_selection'] = late / cop
s['check_pooled_share_copied_bytes_first_close_after_selection'] = sum(v['_late'][2] for v in out['per_fs'].values()) / cop
for v in out['per_fs'].values(): v.pop('_late')
out['summary'] = s; out['pooled'] = {k: v.tolist() for k, v in tot.items()}
print(json.dumps(s, indent=1))
json.dump(out, open(outp, 'w'), indent=1)
print('done', f'{time.time() - t_start:.0f}s')
