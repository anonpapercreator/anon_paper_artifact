"""e21: time from selection to protection when it includes the wait for a later version (assumption A4).

From the library-server aggregates of e19 (A and D to I, before and after the change): the mean time from
selection to the first completed copy of the selected version; for selected versions whose copies all failed,
the mean time to the first completed copy of a later version; the share of selected data with no completed copy
of any version in the period. The change in exposure to protection with that time held at either period's value,
from the replay sums of e20 (rule: protection possible at selection).

usage: python3 experiments/e21_review_checks/failed_copies.py OUT_JSON      (from the repository root)
"""
import importlib, json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(EXP, 'e19_protection_delay')); an = importlib.import_module('analyse')
U = os.path.join(EXP, 'e19_protection_delay', 'results'); POOL7 = list('ADEFGHI'); res = {}
for w, agg, ver in (('W1', 'agg_full_w1.tsv.gz', 'ver_w1.tsv.gz'), ('W3', 'agg_full_w3.tsv.gz', 'ver_w3.tsv.gz')):
    F, _ = an.load(os.path.join(U, agg), w); F = F[F.lab.isin(POOL7)]; t0, t1 = an.WIN[w]
    ok = F.ngroups > 0
    d1 = float(np.average(F.d1_h[ok], weights=F.bytes[ok]))
    V = pd.read_csv(os.path.join(U, ver), sep='\t', dtype={'mount': str})
    V['lab'] = V.mount.str.replace('/gpfs/', '', regex=False).str.upper().map(an.LAB)
    V = V[V.lab.isin(POOL7) & (V.start_hour * 3600 >= t0) & (V.start_hour * 3600 < t1)]
    later = V[V.outcome != 'none']
    t_later = float(np.average(later.h_to_first.astype(float) + .5, weights=later.bytes))   # hour bins, centre
    sel = float(F.bytes.sum()); good = float(F.bytes[ok].sum())
    res[w] = {'selected_TB': sel / 1e12, 'share_selected_version_failed': 1 - good / sel,
              'share_no_completed_copy_of_any_version': float(V.bytes[V.outcome == 'none'].sum()) / sel,
              'T_selected_version_h': d1, 'T_later_version_h': t_later,
              'T_all_protected_h': (d1 * good + t_later * float(later.bytes.sum())) / (good + float(later.bytes.sum()))}
J = json.load(open(os.path.join(EXP, 'e20_atime_replay', 'results', 'w3_write_rules.json')))
a = np.sum([np.array(J['per_fs'][l]['sums']['create']['act']) for l in POOL7], axis=0)
c = np.sum([np.array(J['per_fs'][l]['sums']['create']['cf']) for l in POOL7], axis=0)
Ca, Va, Cc, Vc = a[1] / a[0], a[2] / a[0] / 3600, c[1] / c[0], c[2] / c[0] / 3600
res['change'] = {f'T_held_at_{w}': {'T_h': res[w]['T_all_protected_h'],
                                     'V_old_h': Vc + Cc * res[w]['T_all_protected_h'],
                                     'V_new_h': Va + Ca * res[w]['T_all_protected_h'],
                                     'ratio': (Vc + Cc * res[w]['T_all_protected_h']) / (Va + Ca * res[w]['T_all_protected_h'])}
                 for w in ('W1', 'W3')}
json.dump(res, open(sys.argv[1], 'w'), indent=1, default=float); print(json.dumps(res, indent=1, default=float))
