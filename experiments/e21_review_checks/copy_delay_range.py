"""Sensitivity of the hourly-run projection to a longer copy delay (review 5).

The projection of Section 7.3 adds the measured mean time from selection to the first
completed copy (A to I, observation period) to both schedules, so the added unprotected
volume is the same under 6-hour and hourly runs (derived_links.json, write_rules:
TB_*_first_copy - TB_*). After the change to 4-hour runs, the mean time to the third copy
on A and D to I rose by the factor d3(W3)/d3(W1) (pool7.json), and the time to the first
copy by d1(W3)/d1(W1). Here the added volume under hourly runs is scaled by the larger
of the two factors, and by 2 as a stronger case, while the 6-hour value stays as measured.

Usage: copy_delay_range.py <e20 results dir> <out.json>
"""
import sys, os, json

e20, out = sys.argv[1:3]
d = json.load(open(os.path.join(e20, 'derived_links.json')))['write_rules']
p = json.load(open(os.path.join(e20, 'pool7.json')))
f3 = p['W3']['d3_mean_h'] / p['W1']['d3_mean_h']
f1 = p['W3']['d1_mean_h'] / p['W1']['d1_mean_h']
res = {'factor_third_copy': f3, 'factor_first_copy': f1}
for rule in ('write1', 'write'):          # protection after the first / the last write close
    r = d[rule]
    add6 = r['TB_6h_first_copy'] - r['TB_6h']
    add1 = r['TB_1h_first_copy'] - r['TB_1h']
    out_r = {'TB_6h': r['TB_6h_first_copy'], 'TB_1h_measured_delay': r['TB_1h_first_copy'],
             'fold_measured_delay': r['TB_6h_first_copy'] / r['TB_1h_first_copy'],
             'added_TB_6h': add6, 'added_TB_1h': add1}
    for name, k in (('larger_factor', max(f1, f3)), ('double', 2.0)):
        tb1 = r['TB_1h'] + k * add1
        out_r[f'TB_1h_{name}'] = tb1
        out_r[f'fold_{name}'] = r['TB_6h_first_copy'] / tb1
    res[rule] = out_r
json.dump(res, open(out, 'w'), indent=1)
print(json.dumps(res, indent=1))
