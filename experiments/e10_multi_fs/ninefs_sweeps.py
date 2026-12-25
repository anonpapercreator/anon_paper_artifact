"""Figure 4 of the paper: closed-form costs on A to I from the released first-month lifecycles.

(a) exposure by volume as the run interval p varies from 0 to 12 h with a = 30 min, with the bound a + p/2;
(b) fraction copied and exposure by volume as the age threshold a varies from 0 to 7 days with p = 6 h.
Same estimator and closed forms as pipeline.py (Kaplan-Meier by volume, deletions at T_hi).

usage (repository root): python3 experiments/e10_multi_fs/ninefs_sweeps.py OUTDIR
writes ninefs_sweep_p.csv, ninefs_sweep_a.csv and ninefs_production.csv (the paper's data/ folder holds copies)
and prints exposure at 6-hour runs relative to the bound.
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'tools'))
import pipeline as P
from lifecycle_release import load

M, H = 60, 3600
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
p_grid = np.round(np.r_[0, np.arange(1, 49) * 0.25], 4) * H
a_grid = np.unique(np.r_[0, np.geomspace(60, 7 * 86400, 80), 30 * M])
TP = {'p_h': p_grid / H}; TA = {'a_h': a_grid / H}; prod = {}
for fs in 'ABCDEFGHI':
    L = load(os.path.join(os.environ.get('REL_ROOT', os.path.join(ROOT, 'data')), 'lifecycles', 'aug_sep', f'{fs}.parquet'))
    E = (L.status.astype(str) != 'censored').to_numpy().astype(float)
    S = P.KM(L.T_hi.to_numpy(), E).S(L.bytes.to_numpy()); del L
    TP[f'V_{fs}'] = [P.CV(S, 30 * M, p)[1] for p in p_grid]
    ca = [P.CV(S, a, 6 * H) for a in a_grid]
    TA[f'C_{fs}'] = [c for c, v in ca]; TA[f'V_{fs}'] = [v for c, v in ca]
    prod[fs] = P.CV(S, 30 * M, 6 * H)
TP = pd.DataFrame(TP); TP['bound'] = 0.5 + TP.p_h / 2; TA = pd.DataFrame(TA)
TP.round(5).to_csv(os.path.join(out, 'ninefs_sweep_p.csv'), index=False)
TA.round(5).to_csv(os.path.join(out, 'ninefs_sweep_a.csv'), index=False)
pd.DataFrame({fs: {'C': c, 'V': v} for fs, (c, v) in prod.items()}).T.round(5).rename_axis('fs').to_csv(os.path.join(out, 'ninefs_production.csv'))
print('exposure at a = 30 min, p = 6 h, relative to the bound 3.5 h:',
      {fs: round(TP.loc[TP.p_h == 6, f'V_{fs}'].item() / 3.5, 3) for fs in 'ABCDEFGHI'})
