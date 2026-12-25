"""e22: first-month e10 results without and with the hard-link rule (e15 Amendment 3), per file system and pooled.
usage: python3 compare_e10.py OUT_JSON   (from experiments/e22_hard_links)"""
import json, sys, glob, os
R0, R1 = '../e10_multi_fs/results_completed', '../e10_multi_fs/results_completed_links'
LAB = {'A': 'A', 'B': 'B', 'C': 'C', 'D': 'D', 'E': 'E', 'F': 'F', 'G': 'G',
       'H': 'H', 'I': 'I', 'J': 'J', 'K': 'K', 'L': 'L'}
KEYS = ['lifecycles', 'TB_written', 'status.death', 'status.reuse', 'top5_share_deleted',
        'bytes.S_30m', 'bytes.S_1d', 'bytes.S_28d', 'bytes.C6', 'bytes.V6_h', 'bytes.Vratio_1h', 'bytes.Cinc_1h_pct',
        'bytes.waste_28d', 'count.S_30m', 'count.S_1d', 'count.Vratio_1h', 'count.Cinc_1h_pct', 'count.waste_28d']
def get(d, k):
    for p in k.split('.'): d = d.get(p, {}) if isinstance(d, dict) else {}
    return d if isinstance(d, (int, float)) else None
out = {}
for fs, lab in LAB.items():
    a = json.load(open(f'{R0}/{fs}_results.json')); b = json.load(open(f'{R1}/{fs}_results.json'))
    out[lab] = {k: [get(a, k), get(b, k)] for k in KEYS}
json.dump(out, open(sys.argv[1], 'w'), indent=1)
w = 9
print('fs  ' + ' '.join(f'{k[:16]:>17}' for k in KEYS[:9]))
for lab, d in out.items():
    print(f'{lab:3s} ' + ' '.join(f'{(d[k][0] or 0):8.4g}>{(d[k][1] or 0):<8.4g}' for k in KEYS[:9]))
print()
print('fs  ' + ' '.join(f'{k[:16]:>17}' for k in KEYS[9:]))
for lab, d in out.items():
    print(f'{lab:3s} ' + ' '.join(f'{(d[k][0] or 0):8.4g}>{(d[k][1] or 0):<8.4g}' for k in KEYS[9:]))
