"""Exploratory: does the survival curve improve on a prediction from the run times alone?

For each primary file system and post-change month, the run-log benchmark uses the run log alone
(no lifetimes and no creation times), as if every file survived to selection:
    B = (a + p_pre/2) / (a + E[P^2]/(2 E[P]))
with a = 0.5 h, p_pre the file system's mean interval before the change, and the
second term computed from the logged intervals of the month (the registered
prediction files hold both). M is the registered model prediction and R the replayed
reduction (exposure by volume, to selection). Not registered.

Usage: timing_vs_model.py <e15 dir> <out.csv>
"""
import sys, os, json, csv

e15, out = sys.argv[1:3]
A = 0.5
months = (('first post-change', 'predictions_amended.json', 'W3_mean_wait_h', 'results_eval'),
          ('second post-change', 'results_w4_pred/predictions.json', 'W4_mean_wait_h', 'results_w4_eval'))
rows = []
for month, pfile, wkey, rdir in months:
    pred = json.load(open(os.path.join(e15, pfile)))['per_fs']
    outc = json.load(open(os.path.join(e15, rdir, 'outcomes.json')))['units']
    for fs in ['A', 'D', 'E', 'F', 'G', 'H', 'I']:
        p = pred[fs]
        B = (A + p['p_pre_h'] / 2) / (A + p[wkey])
        M = outc[fs]['bytes']['R_pred']
        R = outc[fs]['bytes']['R_real']
        rows.append({'month': month, 'fs': fs, 'timing_B': B, 'model_M': M, 'replay_R': R,
                     'abs_err_B': abs(B - R), 'abs_err_M': abs(M - R)})
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader(); w.writerows(rows)
for month in ('first post-change', 'second post-change'):
    r = [x for x in rows if x['month'] == month]
    mb = sum(x['abs_err_B'] for x in r) / len(r); mm = sum(x['abs_err_M'] for x in r) / len(r)
    closer = sum(x['abs_err_M'] < x['abs_err_B'] for x in r)
    print(f'{month}: MAE timing {mb:.4f}, model {mm:.4f}, model closer on {closer} of {len(r)}')
    for x in r:
        if x['fs'] == 'D':
            print(f"  D: timing {x['timing_B']:.4f}, model {x['model_M']:.4f}, replay {x['replay_R']:.4f}")
nd = [x for x in rows if x['fs'] != 'D']
print(f"without D: mean improvement {sum(x['abs_err_B']-x['abs_err_M'] for x in nd)/len(nd):.5f}")
