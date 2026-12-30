"""Per-file-system results of the change, for the figure in Section 8.

For each post-change month and each primary file system (and pooled), writes the
registered prediction, the realized reduction by volume with its 95% interval, and the
run-log benchmark of timing_vs_model.py (pooled: blank).

Usage: change_by_fs.py <e15 dir> <timing_vs_model.csv> <out.csv>
"""
import sys, os, json, csv
e15, tcsv, out = sys.argv[1:4]
timing = {(r['month'], r['fs']): float(r['timing_B']) for r in csv.DictReader(open(tcsv))}
rows = []
for k, (month, rdir) in enumerate((('first post-change', 'results_eval'),
                                   ('second post-change', 'results_w4_eval'))):
    u = json.load(open(os.path.join(e15, rdir, 'outcomes.json')))['units']
    for pos, fs in enumerate(['A', 'D', 'E', 'F', 'G', 'H', 'I', 'pooled']):
        b = u[fs]['bytes']
        lo, hi = b['R_real_ci95']
        rows.append({'month': k + 1, 'fs': fs, 'y': 8 - pos - (0.5 if fs == 'pooled' else 0),
                     'pred': round(b['R_pred'], 4), 'real': round(b['R_real'], 4),
                     'lo': round(lo, 4), 'hi': round(hi, 4),
                     'err_lo': round(b['R_real'] - lo, 4), 'err_hi': round(hi - b['R_real'], 4),
                     'timing': round(timing[(month, fs)], 4) if fs != 'pooled' else ''})
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(open(out).read())
