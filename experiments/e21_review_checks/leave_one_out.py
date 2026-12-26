"""Exploratory sensitivity of the change results to each file system (Section 8).

For each post-change month, pools the committed per-file-system replay sums of e15
over the seven primary file systems, and again with each one left out. Reports the
reduction in exposure by volume (R), the minutes saved per byte, and the added archive
volume (percent). For the pool without D it also reports 95% cluster-bootstrap
intervals from the committed replicates, and each file system's share of the net added
volume. Pooling is the same as in e15 evaluate.py: per-file-system six-sum vectors
(bytes, bytes copied, byte-seconds, files, files copied, file-seconds) are summed.

Usage: leave_one_out.py <e15 dir> <out.csv> <out.json>
"""
import sys, os, csv, json
import numpy as np

e15, out_csv, out_json = sys.argv[1:4]
FS = ['A', 'D', 'E', 'F', 'G', 'H', 'I']
MONTHS = (('first post-change', 'results_eval'), ('second post-change', 'results_w4_eval'))


def measures(act, cf):
    """act, cf: arrays whose last axis is the six sums."""
    v_act = act[..., 2] / act[..., 0] / 3600.0   # exposure by volume, hours
    v_cf = cf[..., 2] / cf[..., 0] / 3600.0
    return {'R': v_cf / v_act,
            'min_saved': 60.0 * (v_cf - v_act),
            'added_pct': 100.0 * (act[..., 1] / cf[..., 1] - 1.0)}


def ci(x):
    return [round(float(np.percentile(x, 2.5)), 4), round(float(np.percentile(x, 97.5)), 4)]


rows, summary = [], {}
for k, (month, rdir) in enumerate(MONTHS):
    Z = {fs: np.load(os.path.join(e15, rdir, f'{fs}_reps.npz')) for fs in FS}
    net = {fs: float(Z[fs]['act_point'][1] - Z[fs]['cf_point'][1]) for fs in FS}
    tot = sum(net.values())
    for left_out in ['none'] + FS:
        keep = [fs for fs in FS if fs != left_out]
        m = measures(sum(Z[fs]['act_point'] for fs in keep), sum(Z[fs]['cf_point'] for fs in keep))
        rows.append({'month': k + 1, 'left_out': left_out,
                     'R': round(float(m['R']), 4),
                     'min_saved': round(float(m['min_saved']), 2),
                     'added_pct': round(float(m['added_pct']), 3),
                     'share_of_net_added_pct': '' if left_out == 'none'
                     else round(100.0 * net[left_out] / tot, 1)})
    keep = [fs for fs in FS if fs != 'D']
    mb = measures(sum(Z[fs]['act'] for fs in keep), sum(Z[fs]['cf'] for fs in keep))
    lo = [r for r in rows if r['month'] == k + 1 and r['left_out'] != 'none']
    summary[month] = {
        'net_added_TB': round(tot / 1e12, 3),
        'without_D': {'R_ci95': ci(mb['R']), 'added_pct_ci95': ci(mb['added_pct']),
                      'min_saved_ci95': ci(mb['min_saved'])},
        'range_over_one_left_out': {
            'R': [min(r['R'] for r in lo), max(r['R'] for r in lo)],
            'added_pct': [min(r['added_pct'] for r in lo), max(r['added_pct'] for r in lo)],
            'min_saved': [min(r['min_saved'] for r in lo), max(r['min_saved'] for r in lo)]}}

with open(out_csv, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
json.dump(summary, open(out_json, 'w'), indent=1)
print(open(out_csv).read())
print(json.dumps(summary, indent=1))
