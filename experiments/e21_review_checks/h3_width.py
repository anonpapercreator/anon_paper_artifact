"""Would H3 pass if the model were exactly right? (review 5)

For each unit (file system, pooled) and weighting, H3 requires the 95% intervals of
V_act/V_model and C_act/C_model to lie within [0.95, 1.05]. Re-centring each percentile
interval on 1 (interval - point + 1) gives the interval that the same bootstrap spread
would give if the replay equalled the model. H3 can pass in that case only if both
re-centred intervals lie within [0.95, 1.05]; a failure then comes from the width of
the interval alone.

Usage: h3_width.py <e15 dir> <out.csv>
"""
import sys, json, csv, os

e15, out = sys.argv[1:3]
rows = []
for month, sub in (('first post-change', 'results_eval'), ('second post-change', 'results_w4_eval')):
    units = json.load(open(os.path.join(e15, sub, 'outcomes.json')))['units']
    for u in ['A', 'D', 'E', 'F', 'G', 'H', 'I', 'pooled']:
        for w in ('bytes', 'count'):
            e = units[u][w]
            r = {'month': month, 'unit': u, 'weight': w}
            ok = True
            for q in ('V', 'C'):
                pt = e[f'{q}_act_over_model']; lo, hi = e[f'{q}_act_over_model_ci95']
                r[f'{q}_point'] = pt; r[f'{q}_lo'] = lo; r[f'{q}_hi'] = hi
                r[f'{q}_width'] = hi - lo
                clo, chi = lo - pt + 1, hi - pt + 1
                r[f'{q}_centred_lo'] = clo; r[f'{q}_centred_hi'] = chi
                ok &= (0.95 <= clo) and (chi <= 1.05)
            r['H3_met'] = e['H3_met']
            r['H3_possible_if_exact'] = ok
            rows.append(r)

with open(out, 'w', newline='') as f:
    wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    wr.writeheader(); wr.writerows(rows)
for r in rows:
    print(f"{r['month']:<19} {r['unit']:<6} {r['weight']:<5} V {r['V_point']:.3f} [{r['V_lo']:.3f}, {r['V_hi']:.3f}] "
          f"width {r['V_width']:.3f}  C width {r['C_width']:.3f}  met {r['H3_met']!s:<5} possible if exact {r['H3_possible_if_exact']}")
