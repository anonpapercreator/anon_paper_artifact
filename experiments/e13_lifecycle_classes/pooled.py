"""e13 pooled results over the file systems analysed (ANALYSIS_PLAN.md).

Pools the per-file-system deaths (results/<fs>_deaths_le28d.parquet). Shares are
weighted sums over all file systems. 95% intervals from one joint cluster bootstrap over
(file system, directory tree) clusters, 400 replicates, seed 13.
Sensitivity (amendment 1): shares after removing the k trees with the most deleted bytes,
k = 1, 5, 10, over the pooled set; and leave one file system out.

usage: python3 pooled.py --fs A D E F G H I --out results/pooled_seven.json
"""
import argparse, json, os
import numpy as np, pandas as pd

DAY, M = 86400, 60
BINS = [('all', -1, 28 * DAY), ('lt30m', -1, 30 * M), ('30m_1d', 30 * M, DAY), ('1d_28d', DAY, 28 * DAY)]


def shares(age, r1, w):
    out = {}
    for nm, lo, hi in BINS:
        m = (age > lo) & (age <= hi); ww = w * m
        out[nm] = float((ww * r1).sum() / ww.sum()) if ww.sum() > 0 else None
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fs', nargs='+', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--res', default='results'); ap.add_argument('--reps', type=int, default=400)
    ap.add_argument('--seed', type=int, default=13)
    a = ap.parse_args()
    D = []
    for i, fs in enumerate(a.fs):
        x = pd.read_parquet(os.path.join(a.res, f'{fs}_deaths_le28d.parquet'), columns=['tc', 'td', 'bytes', 'prefix', 'nread'])
        x['fsi'] = i; D.append(x)
    D = pd.concat(D, ignore_index=True)
    age = (D.td - D.tc).to_numpy(); r1 = (D.nread > 0).to_numpy().astype(float); by = D.bytes.to_numpy()
    cl = np.unique(np.c_[D.fsi.to_numpy().astype(np.uint64), D.prefix.to_numpy()], axis=0, return_inverse=True)[1].ravel()
    NC = cl.max() + 1; one = np.ones(len(D))
    res = {'file_systems': a.fs, 'deaths_le_28d': int(len(D)), 'TB_deleted_le_28d': float(by.sum() / 1e12),
           'clusters': int(NC), 'R1_share': {'count': shares(age, r1, one), 'bytes': shares(age, r1, by)}}
    rng = np.random.default_rng(a.seed); B = {'count': [], 'bytes': []}
    for _ in range(a.reps):
        mm = rng.multinomial(NC, np.full(NC, 1 / NC))[cl].astype(float)
        B['count'].append(shares(age, r1, mm)); B['bytes'].append(shares(age, r1, mm * by))
    res['R1_share_ci95'] = {wn: {nm: [float(np.nanpercentile([np.nan if x[nm] is None else x[nm] for x in B[wn]], q)) for q in (2.5, 97.5)]
                                 for nm, _, _ in BINS} for wn in B}
    # per file system, point estimates (same definitions)
    res['per_fs'] = {}
    for i, fs in enumerate(a.fs):
        m = D.fsi.to_numpy() == i
        res['per_fs'][fs] = {'deaths': int(m.sum()), 'TB_deleted': float(by[m].sum() / 1e12),
                             'count': shares(age[m], r1[m], one[m]), 'bytes': shares(age[m], r1[m], by[m])}
    # amendment 1: concentration sensitivity
    tb = pd.Series(by).groupby(cl).sum().sort_values(ascending=False)
    res['drop_top_trees'] = {}
    for k in (1, 5, 10):
        keep = ~np.isin(cl, tb.index[:k].to_numpy())
        res['drop_top_trees'][str(k)] = {'share_of_deleted_bytes_removed': float(tb.iloc[:k].sum() / tb.sum()),
                                         'count': shares(age[keep], r1[keep], one[keep]), 'bytes': shares(age[keep], r1[keep], by[keep])}
    res['leave_one_fs_out'] = {}
    for i, fs in enumerate(a.fs):
        keep = D.fsi.to_numpy() != i
        res['leave_one_fs_out'][fs] = {'count': shares(age[keep], r1[keep], one[keep]), 'bytes': shares(age[keep], r1[keep], by[keep])}
    res['reps'] = a.reps; res['seed'] = a.seed
    json.dump(res, open(a.out, 'w'), indent=1)
    print(json.dumps({k: res[k] for k in ('deaths_le_28d', 'TB_deleted_le_28d', 'clusters', 'R1_share', 'R1_share_ci95')}, indent=1))


if __name__ == '__main__':
    main()
