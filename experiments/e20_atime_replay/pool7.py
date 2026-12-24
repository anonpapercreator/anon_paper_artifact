"""e20 step 7: e19 copy times and failed versions on matching pools (A and D to I) before and after the change, and the
change in exposure with completed-copy times added by (A4) under the create, first-close and last-close rules.
e19/analyse.py pools the first month over A to I and the post-change month over A and D to I; its R_third_copy (1.256)
mixes the two pools. This script uses A and D to I in both months.

usage: python3 pool7.py OUT_JSON
"""
import sys, os, json, importlib
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(EXP, 'e19_protection_delay')); an = importlib.import_module('analyse')
U = os.path.join(EXP, 'e19_protection_delay', 'results'); POOL7 = list('ADEFGHI'); res = {}
for w, agg, ver in (('W1', 'agg_full_w1.tsv.gz', 'ver_w1.tsv.gz'), ('W3', 'agg_full_w3.tsv.gz', 'ver_w3.tsv.gz')):
    F, _ = an.load(os.path.join(U, agg), w); F = F[F.lab.isin(POOL7)]; t0, t1 = an.WIN[w]
    s = an.summ(F); ci1, _ = an.boot_mean(F, 'd1_h', 'bytes'); ci3, _ = an.boot_mean(F, 'd3_h', 'bytes')
    V = pd.read_csv(os.path.join(U, ver), sep='\t', dtype={'mount': str}); V['lab'] = V.mount.str.replace('/gpfs/', '', regex=False).str.upper().map(an.LAB)
    V = V[V.lab.isin(POOL7) & (V.start_hour * 3600 >= t0) & (V.start_hour * 3600 < t1)]
    L = V[V.outcome != 'none']; L3 = V[V.outcome == 'later3']
    res[w] = {'d1_mean_h': s['d1_h_bytes']['mean'], 'd1_ci': ci1, 'd3_mean_h': s['d3_h_bytes']['mean'], 'd3_ci': ci3, 'd3_p95_h': s['d3_h_bytes']['p95'],
              'no_copy_share_bytes': float(F.bytes[F.ngroups == 0].sum() / F.bytes.sum()),
              'failed_outcome_share_bytes': V.groupby('outcome').bytes.sum().div(V.bytes.sum()).to_dict(),
              'h_to_later_first_copy_mean': float(np.average(L.h_to_first.astype(float) + .5, weights=L.bytes)),
              'h_to_later_three_copies_mean': float(np.average(L3.h_to_last.astype(float) + .5, weights=L3.bytes))}
J = json.load(open(os.path.join(HERE, 'results', 'w3_write_rules.json')))
res['change'] = {}
for rule in ('create', 'write1', 'write'):
    a = np.sum([np.array(J['per_fs'][l]['sums'][rule]['act']) for l in POOL7], axis=0)
    c = np.sum([np.array(J['per_fs'][l]['sums'][rule]['cf']) for l in POOL7], axis=0)
    Ca, Va, Cc, Vc = a[1] / a[0], a[2] / a[0] / 3600, c[1] / c[0], c[2] / c[0] / 3600
    res['change'][rule] = {'R_selection': Vc / Va,
                           'R_first_copy': (Vc + Cc * res['W1']['d1_mean_h']) / (Va + Ca * res['W3']['d1_mean_h']),
                           'R_third_copy': (Vc + Cc * res['W1']['d3_mean_h']) / (Va + Ca * res['W3']['d3_mean_h'])}
json.dump(res, open(sys.argv[1], 'w'), indent=1, default=float); print(json.dumps(res, indent=1, default=float))
