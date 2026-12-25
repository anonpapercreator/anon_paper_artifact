"""Trade-off curves for file systems A and D (paper Figure 4, review 5).

For p = 0, 1, 4 and 6 h, the fraction of written data copied (C/rho) and the exposure (V/rho, hours),
both by volume, as the age threshold a varies from 0 to 7 days, with the closed forms (2) and the
Kaplan-Meier survival curve by volume of the released first-month lifecycles (rule for hard links;
deletions at T_hi), as in ninefs_sweeps.py. Also the points (a = 30 min, p = 6, 4, 1 h) and the
bound a + p/2 at each point.

usage (repository root): python3 experiments/e10_multi_fs/tradeoff_ad.py OUTDIR
writes tradeoff_ad_curves.csv and tradeoff_ad_points.csv
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'tools'))
import pipeline as P
from lifecycle_release import load

M, H = 60, 3600
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
a_grid = np.unique(np.r_[0, np.geomspace(60, 7 * 86400, 120), 30 * M])
curves, points = [], []
for fs in 'AD':
    L = load(os.path.join(os.environ.get('REL_ROOT', os.path.join(ROOT, 'data')), 'lifecycles', 'aug_sep', f'{fs}.parquet'))
    E = (L.status.astype(str) != 'censored').to_numpy().astype(float)
    S = P.KM(L.T_hi.to_numpy(), E).S(L.bytes.to_numpy()); del L
    for p_h in (0, 1, 4, 6):
        for a in a_grid:
            c, v = P.CV(S, a, p_h * H)
            curves.append({'fs': fs, 'p_h': p_h, 'a_h': a / H, 'C': c, 'V_h': v})
    for p_h in (6, 4, 1):
        c, v = P.CV(S, 30 * M, p_h * H)
        points.append({'fs': fs, 'p_h': p_h, 'a_h': 0.5, 'C': c, 'V_h': v, 'bound_h': 0.5 + p_h / 2})
C = pd.DataFrame(curves); Q = pd.DataFrame(points)
C.round(6).to_csv(os.path.join(out, 'tradeoff_ad_curves.csv'), index=False)
Q.round(6).to_csv(os.path.join(out, 'tradeoff_ad_points.csv'), index=False)
print(Q.round(4).to_string(index=False))
