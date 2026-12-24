"""Extra model results (December 2, 2026).
R2: hourly runs with a parallel engine. Like-for-like rows add the same run time to the 6 h baseline.
    Runs are scheduled from their end, so a run of r minutes
    lengthens the interval to 60 + r minutes; r = 15 and 18 min (18 min = longest single run recorded).
R1: volume against count weighting. Hourly-run results by volume and by count per file system are
    read from e10_multi_fs/results (all 12 file systems).
Pooled = per-file-system model weighted by bytes written (or files), as in pooled_periods.py.
usage: review_extra.py OUT_JSON E10_RESULTS_DIR LABEL=LIFECYCLES.parquet [...]"""
import sys, json, glob, os, numpy as np, pandas as pd
HOR = 29 * 86400; GRID = np.linspace(0, HOR, 29 * 24 * 60 + 1); DX = GRID[1] - GRID[0]; h = 3600; a = 1800
PS = [6, 6.25, 6.3, 1, 1.25, 1.3, 2, 2.3]; acc = {wn: {p: [0.0, 0.0] for p in PS} for wn in ('bytes', 'count')}; tot = {'bytes': 0.0, 'count': 0.0}
for spec in sys.argv[3:]:
    k, pth = spec.split('=', 1)
    L = pd.read_parquet(pth, columns=['T_hi', 'status', 'bytes'])
    E = (L.status.astype(str) != 'censored').to_numpy().astype(float); T = L.T_hi.to_numpy(); b = L.bytes.to_numpy().astype(float)
    ut, g = np.unique(T, return_inverse=True); gi = np.searchsorted(ut, GRID, side='right') - 1
    for wn, w in (('bytes', b), ('count', np.ones(len(b)))):
        wd = np.bincount(g, w * E, len(ut)); wa = np.bincount(g, w, len(ut)); ar = w.sum() - np.r_[0, np.cumsum(wa)[:-1]]
        s = np.cumprod(1 - np.divide(wd, ar, out=np.zeros_like(wd), where=ar > 0)); S = np.where(gi >= 0, s[np.maximum(gi, 0)], 1.0)
        G = np.r_[0, np.cumsum((S[1:] + S[:-1]) / 2 * DX)]; H = np.r_[0, np.cumsum((G[1:] + G[:-1]) / 2 * DX)]
        for p in PS:
            P = p * h
            acc[wn][p][0] += (np.interp(a + P, GRID, G) - np.interp(a, GRID, G)) / P * w.sum()
            acc[wn][p][1] += (np.interp(a + P, GRID, H) - np.interp(a, GRID, H)) / P / h * w.sum()
        tot[wn] += w.sum()
out = {'pooled_parallel': {}}
for wn in acc:
    r = {p: (acc[wn][p][0] / tot[wn], acc[wn][p][1] / tot[wn]) for p in PS}
    out['pooled_parallel'][wn] = {f'p{p}h': {'V_h': r[p][1], 'C': r[p][0], 'reduction_vs_6h': r[6][1] / r[p][1],
                                              'added_writes_pct': 100 * (r[p][0] / r[6][0] - 1)} for p in PS}
    # like-for-like: the same run time r added to the 6 h baseline and to the shorter interval
    out['pooled_parallel'][wn]['like_for_like'] = {
        f'{q}h+{rr}min_vs_6h+{rr}min': {'reduction': r[6 + rr / 60][1] / r[q + rr / 60][1],
                                        'added_writes_pct': 100 * (r[q + rr / 60][0] / r[6 + rr / 60][0] - 1),
                                        'V_h_baseline': r[6 + rr / 60][1], 'V_h': r[q + rr / 60][1]}
        for q, rr in ((1, 15), (1, 18), (2, 18))}
per = {}
for f in sorted(glob.glob(os.path.join(sys.argv[2], '*_results.json'))):
    d = json.load(open(f))
    if 'bytes' not in d: continue
    per[d['fs']] = {wn: {'Vratio_1h': d[wn]['Vratio_1h'], 'Cinc_1h_pct': d[wn]['Cinc_1h_pct'], 'S_1d': d[wn]['S_1d']} for wn in ('bytes', 'count')}
out['per_fs_weighting'] = per
for wn in ('bytes', 'count'):
    v = [x[wn]['Vratio_1h'] for x in per.values()]; out[f'Vratio_1h_range_{wn}'] = [min(v), max(v)]
json.dump(out, open(sys.argv[1], 'w'), indent=1); print(json.dumps({k: v for k, v in out.items() if k != 'per_fs_weighting'}, indent=1))
