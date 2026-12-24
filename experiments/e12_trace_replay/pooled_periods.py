"""Model C/rho and V/rho for p = 6, 2 and 1 h (a = 30 min), per file system and pooled by bytes
written, from the Kaplan-Meier curve by volume of each file system (e08/e10 estimator).
Pooling by bytes reproduces the paper's pooled headline (2.94 -> 0.87 h, 3.38-fold, +3.0%).
usage: pooled_periods.py OUT_JSON LABEL=LIFECYCLES.parquet [...]"""
import sys, json, numpy as np, pandas as pd
HOR = 29 * 86400; GRID = np.linspace(0, HOR, 29 * 24 * 60 + 1); DX = GRID[1] - GRID[0]; h = 3600; a = 1800
out = {'per_fs': {}}; acc = {p: [0.0, 0.0] for p in (6, 2, 1)}; W = 0.0
for spec in sys.argv[2:]:
    k, pth = spec.split('=', 1)
    L = pd.read_parquet(pth, columns=['T_hi', 'status', 'bytes'])
    E = (L.status.astype(str) != 'censored').to_numpy().astype(float); T = L.T_hi.to_numpy(); b = L.bytes.to_numpy()
    ut, g = np.unique(T, return_inverse=True); gi = np.searchsorted(ut, GRID, side='right') - 1
    wd = np.bincount(g, b * E, len(ut)); wa = np.bincount(g, b, len(ut)); ar = b.sum() - np.r_[0, np.cumsum(wa)[:-1]]
    s = np.cumprod(1 - np.divide(wd, ar, out=np.zeros_like(wd), where=ar > 0)); S = np.where(gi >= 0, s[np.maximum(gi, 0)], 1.0)
    G = np.r_[0, np.cumsum((S[1:] + S[:-1]) / 2 * DX)]; H = np.r_[0, np.cumsum((G[1:] + G[:-1]) / 2 * DX)]
    out['per_fs'][k] = {}
    for p in acc:
        P = p * h; C = (np.interp(a + P, GRID, G) - np.interp(a, GRID, G)) / P; V = (np.interp(a + P, GRID, H) - np.interp(a, GRID, H)) / P / h
        acc[p][0] += C * b.sum(); acc[p][1] += V * b.sum(); out['per_fs'][k][f'p{p}h'] = {'C': float(C), 'V_h': float(V)}
    W += b.sum()
r = {p: (acc[p][0] / W, acc[p][1] / W) for p in acc}; rho = W / (30 * 86400)
out['pooled'] = {f'p{p}h': {'C': float(r[p][0]), 'V_h': float(r[p][1]), 'unprotected_TB': float(rho * r[p][1] * h / 1e12)} for p in r}
for p in (2, 1):
    out['pooled'][f'reduction_6h_vs_{p}h'] = float(r[6][1] / r[p][1]); out['pooled'][f'added_writes_pct_{p}h'] = float(100 * (r[p][0] / r[6][0] - 1))
    out['pooled'][f'added_TB_per_day_{p}h'] = float((r[p][0] - r[6][0]) * W / 30 / 1e12)
json.dump(out, open(sys.argv[1], 'w'), indent=1); print(json.dumps(out['pooled'], indent=1))
