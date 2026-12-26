"""e21: registered secondary measure 1 of e15 (ANALYSIS_PLAN.md Section 8), computed on December 26, 2026,
after the review of v6 found that it had not been reported.

"Files submitted per W3 run (policy log) against the model count prediction from the W3 curve."
Method as for the observation period (e10 pred_fs.py, Section 6.2): the predicted number of files selected
is the model's fraction copied by count (e15 outcomes, model_W3.C_count: the W3 Kaplan-Meier curve by count
at the W3 run intervals) times the number of W3 lifecycles. The logged number is the sum of the records that
the migrate policy of the file system submitted in the W3 window (October 21 to November 19, 2026, UTC).
Per run, both are divided by the number of logged migrate runs in the window.

usage: w3_policy_count.py E15_RESULTS_EVAL_DIR POLICY_LOG_UTC OUT_JSON
"""
import json, os, re, sys
import pandas as pd

res, logf, out = sys.argv[1:4]
W0, W1 = pd.Timestamp('2026-10-21'), pd.Timestamp('2026-11-20')
rows = []
for l in open(logf):
    m = re.search(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d+ .*?[Pp]olicy \'?([A-Za-z0-9]+)_migrate_policy\'? submitted (\d+|no) records', l)
    if m: rows.append((m.group(1), m.group(2).upper(), 0 if m.group(3) == 'no' else int(m.group(3))))
d = pd.DataFrame(rows, columns=['t', 'fs', 'n']).drop_duplicates(); d['t'] = pd.to_datetime(d.t)
d = d[(d.t >= W0) & (d.t < W1)]
R = {}
for fs in ['A', 'D', 'E', 'F', 'G', 'H', 'I', 'B', 'C']:
    o = json.load(open(os.path.join(res, f'{fs}_outcomes.json')))
    g = d[d.fs == fs]; nr = int(len(g)); sub = int(g.n.sum())
    pred = o['model_W3']['C_count'] * o['lifecycles']
    R[fs] = {'lifecycles': o['lifecycles'], 'runs': nr, 'submitted': sub, 'predicted': pred,
             'submitted_per_run': sub / nr, 'predicted_per_run': pred / nr, 'log_over_model': sub / pred}
for name, fss in (('A, D to I', list('ADEFGHI')), ('A to I', list('ABCDEFGHI'))):
    s = sum(R[f]['submitted'] for f in fss); p = sum(R[f]['predicted'] for f in fss)
    R[name] = {'submitted': s, 'predicted': p, 'log_over_model': s / p,
               'range_log_over_model': [min(R[f]['log_over_model'] for f in fss), max(R[f]['log_over_model'] for f in fss)]}
json.dump(R, open(out, 'w'), indent=1)
for k, v in R.items(): print(k, {a: (round(b, 4) if isinstance(b, float) else b) for a, b in v.items()})
