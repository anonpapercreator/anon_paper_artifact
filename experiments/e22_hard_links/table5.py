"""e22: per-file-system rows of Table 5 from an e10 results directory (summary_table.json, pred_fs.json).
usage: python3 table5.py E10_RESULTS_DIR"""
import json, sys
R = sys.argv[1]
LAB = {'A': 'A', 'B': 'B', 'C': 'C', 'D': 'D', 'E': 'E', 'F': 'F', 'G': 'G', 'H': 'H', 'I': 'I'}
S = {r['fs']: r for r in json.load(open(f'{R}/summary_table.json'))}
P = json.load(open(f'{R}/pred_fs.json'))
for fs, lab in sorted(LAB.items(), key=lambda x: x[1]):
    r = S[fs]; p = P[fs]
    print(f"{lab} & {r['lifecycles']/1e6:.2f} & {r['TB']:.1f} & {100*r['deleted_frac_count']:.1f} & "
          f"{r['Vr']:.2f} ({r['Vr_ci'][0]:.2f}--{r['Vr_ci'][1]:.2f}) & {r['Ci']:.1f} ({r['Ci_ci'][0]:.1f}--{r['Ci_ci'][1]:.1f}) & "
          f"{100*r['W']:.0f} ({100*r['W_ci'][0]:.0f}--{100*r['W_ci'][1]:.0f}) & {p['pred_all']/1e6:.2f} & {p['submitted']/1e6:.2f} \\\\")
