"""Exploratory: results of the change pooled over all nine file systems, A to I (Section 8).

The plan of e15 names B and C as exploratory file systems with no registered prediction. This script pools the
committed per-file-system replay sums of e15 over four cohorts: the seven primary file systems, the seven without
D, B and C, and all nine. For each post-change month and cohort it reports the replayed volume, the reduction in
exposure by volume (R), the minutes saved per byte and the added archive volume (percent), with 95% intervals from
the committed cluster-bootstrap replicates (400 draws per file system; draw k of every file system is summed). It
also reports each file system's share of the net added volume in the nine-system pool. Pooling is the same as in
e15 evaluate.py: per-file-system six-sum vectors (bytes, bytes copied, byte-seconds, files, files copied,
file-seconds) are summed. The hard-link treatment is that of the registered tests (no rule).

Usage: nine_fs.py <e15 dir> <out.csv> <out.json>
"""
import sys, os, csv, json
import numpy as np

e15, out_csv, out_json = sys.argv[1:4]
ALL = list('ABCDEFGHI')
COHORTS = {'primary seven': list('ADEFGHI'), 'seven without D': list('AEFGHI'),
           'B and C': list('BC'), 'all nine': ALL}
MONTHS = (('first post-change', 'results_eval'), ('second post-change', 'results_w4_eval'))


def measures(act, cf):
    v_act = act[..., 2] / act[..., 0] / 3600.0
    v_cf = cf[..., 2] / cf[..., 0] / 3600.0
    return {'R': v_cf / v_act, 'min_saved': 60.0 * (v_cf - v_act),
            'added_pct': 100.0 * (act[..., 1] / cf[..., 1] - 1.0)}


def ci(x):
    return [round(float(np.percentile(x, 2.5)), 4), round(float(np.percentile(x, 97.5)), 4)]


rows, summary = [], {}
for k, (month, rdir) in enumerate(MONTHS):
    Z = {fs: np.load(os.path.join(e15, rdir, f'{fs}_reps.npz')) for fs in ALL}
    for name, fss in COHORTS.items():
        act_p = sum(Z[f]['act_point'] for f in fss); cf_p = sum(Z[f]['cf_point'] for f in fss)
        mp = measures(act_p, cf_p)
        mb = measures(sum(Z[f]['act'] for f in fss), sum(Z[f]['cf'] for f in fss))
        rows.append({'month': k + 1, 'cohort': name, 'TB_replayed': round(float(act_p[0]) / 1e12, 2),
                     'R': round(float(mp['R']), 4), 'R_lo': ci(mb['R'])[0], 'R_hi': ci(mb['R'])[1],
                     'min_saved': round(float(mp['min_saved']), 2),
                     'min_saved_lo': ci(mb['min_saved'])[0], 'min_saved_hi': ci(mb['min_saved'])[1],
                     'added_pct': round(float(mp['added_pct']), 3),
                     'added_pct_lo': ci(mb['added_pct'])[0], 'added_pct_hi': ci(mb['added_pct'])[1]})
    net = {f: float(Z[f]['act_point'][1] - Z[f]['cf_point'][1]) for f in ALL}
    tot = sum(net.values())
    summary[month] = {'net_added_TB_nine': round(tot / 1e12, 3),
                      'share_of_net_added_pct_nine': {f: round(100 * net[f] / tot, 1) for f in ALL},
                      'share_of_TB_replayed_B_and_C_pct': round(100 * sum(float(Z[f]['act_point'][0]) for f in 'BC')
                                                                / sum(float(Z[f]['act_point'][0]) for f in ALL), 1),
                      'per_fs_added_pct': {f: round(100 * (float(Z[f]['act_point'][1]) / float(Z[f]['cf_point'][1]) - 1), 3)
                                           for f in 'BC'}}

with open(out_csv, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
json.dump(summary, open(out_json, 'w'), indent=1)
print(open(out_csv).read())
print(json.dumps(summary, indent=1))
