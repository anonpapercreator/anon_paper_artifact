"""e21: deletions inferred from inode reuse in the first month (released lifecycles, data/lifecycles/aug_sep).

For each file system A to I: the share of ended lifecycles whose deletion is inferred from inode reuse, and the
gap between the file's last recorded event (T_lo) and the next create on its inode (T_hi), which bounds the
time of the deletion. For F, where most deletions are inferred, the hourly-against-6-hour comparison of the model
with deletions placed at either end of the gap.

usage: python3 experiments/e21_review_checks/inferred_deletions.py OUT_JSON      (from the repository root)
"""
import gc, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'tools'))
from lifecycle_release import load          # noqa: E402
from hsmlife import survival, model        # noqa: E402
DAY, H = 86400.0, 3600.0
ages = survival.grid(29 * DAY, 60)
res = {'per_fs': {}}
for lab in 'ABCDEFGHI':
    L = load(os.path.join(ROOT, 'data', 'lifecycles', 'aug_sep', f'{lab}.parquet'))
    st = L.status.astype(str).to_numpy(); ended = st != 'censored'; reuse = st == 'reuse'
    gap = (L.T_hi - L.T_lo).to_numpy()[reuse]; b = L.bytes.to_numpy()
    r = {'ended': int(ended.sum()), 'inferred': int(reuse.sum()),
         'inferred_share_count': float(reuse.sum() / max(ended.sum(), 1)),
         'inferred_share_bytes': float(b[reuse].sum() / max(b[ended].sum(), 1))}
    if len(gap):
        r.update({'gap_s_median': float(np.median(gap)), 'gap_s_p90': float(np.percentile(gap, 90)),
                  'gap_s_p99': float(np.percentile(gap, 99)), 'gap_share_under_60s': float((gap < 60).mean())})
    if lab == 'F':
        for use in ('T_hi', 'T_lo'):
            Sb, Sc = survival.from_lifecycles(L, ages, use=use)
            for wn, S in (('bytes', Sb), ('count', Sc)):
                C6, V6 = model.costs(S, ages, 1800, 6 * H); C1, V1 = model.costs(S, ages, 1800, 1 * H)
                r[f'{use}_{wn}'] = {'ratio_6h_over_1h': V6 / V1, 'added_writes_pct': 100 * (C1 / C6 - 1),
                                    'copied_then_deleted_28d': float(C6 - S[np.searchsorted(ages, 28 * DAY)])}
    res['per_fs'][lab] = r
    print(lab, json.dumps(r), flush=True)
    del L, st, gap, b; gc.collect()
json.dump(res, open(sys.argv[1], 'w'), indent=1)
