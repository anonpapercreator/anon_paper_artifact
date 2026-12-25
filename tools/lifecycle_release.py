#!/usr/bin/env python3
"""Load the released lifecycle tables and write the files that the analysis scripts read.

The release (data/lifecycles, data/reads; see data/README.md) stores times as integer microseconds and the
directory tree as an index. load() restores the column names and units of the analysis code:
  tc (s, UTC epoch), T_hi, T_lo (s), status (death, reuse, censored), bytes, prefix (tree index, uint64),
  tw, tw1 (s, UTC epoch; first month, A to I), nread (first month, A and D to I).

`python3 tools/lifecycle_release.py materialise` writes, from the repository root:
  experiments/e10_multi_fs/results_completed_links/<L>_lifecycles.parquet   (first month, twelve file systems)
  cache/e20/<L>_tw.parquet, cache/e20/<L>_lifecycles.parquet, cache/e20/<L>_reads.parquet
  cache/e17/<L>_w3_lifecycles.parquet                                   (post-change month, A to I, registered pipeline)
  cache/e17_links/<L>_w3_lifecycles.parquet                             (post-change month, with the rule for hard links)
Rows are in order of creation time. The analyses do not depend on row order.
"""
import os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATUS = pd.CategoricalDtype(['death', 'reuse', 'censored'])


def load(path):
    D = pd.read_parquet(path); tc = D.t_create_us.to_numpy() / 1e6
    L = pd.DataFrame({'tc': tc, 'T_hi': D.life_hi_us.to_numpy() / 1e6})
    L['T_lo'] = D.life_lo_us.to_numpy() / 1e6 if 'life_lo_us' in D else L.T_hi
    L['status'] = pd.Categorical.from_codes(D.status.to_numpy(), dtype=STATUS)
    L['bytes'] = D.bytes.to_numpy().astype(np.float64); L['prefix'] = D.tree.to_numpy().astype(np.uint64)
    for c, d in (('first_write_us', 'tw1'), ('last_write_us', 'tw')):
        x = D[c]
        L[d] = np.where(x.isna(), np.nan, tc + x.fillna(0).to_numpy(dtype=np.int64) / 1e6)
    L['nread'] = D.n_read.astype('Int32')
    return L


def materialise():
    d = os.path.join(ROOT, 'data')
    out10 = os.path.join(ROOT, 'experiments', 'e10_multi_fs', 'results_completed_links'); os.makedirs(out10, exist_ok=True)
    c20 = os.path.join(ROOT, 'cache', 'e20'); c17 = os.path.join(ROOT, 'cache', 'e17'); os.makedirs(c20, exist_ok=True); os.makedirs(c17, exist_ok=True)
    for f in sorted(os.listdir(os.path.join(d, 'lifecycles', 'aug_sep'))):
        lab = f[:-8]; L = load(os.path.join(d, 'lifecycles', 'aug_sep', f))
        L[['tc', 'T_hi', 'T_lo', 'status', 'bytes', 'prefix']].to_parquet(os.path.join(out10, f'{lab}_lifecycles.parquet'))
        if L.tw.notna().any():
            pd.DataFrame({'tw': L.tw.to_numpy(), 'tw1': L.tw1.to_numpy()}).to_parquet(os.path.join(c20, f'{lab}_tw.parquet'))
        r = os.path.join(d, 'reads', 'aug_sep', f)
        if os.path.exists(r):
            R = pd.read_parquet(r)
            L[['tc', 'T_hi', 'T_lo', 'status', 'bytes', 'prefix', 'nread']].assign(nread=L.nread.astype(np.int64)).to_parquet(os.path.join(c20, f'{lab}_lifecycles.parquet'))
            pd.DataFrame({'lid': R.row.to_numpy().astype(np.int64), 't': L.tc.to_numpy()[R.row.to_numpy()] + R.offset_us.to_numpy() / 1e6}).to_parquet(os.path.join(c20, f'{lab}_reads.parquet'))
        print('aug_sep', lab, len(L), flush=True)
    for sub, c in (('oct_nov', c17), ('oct_nov_links', c17 + '_links')):
        os.makedirs(c, exist_ok=True)
        for f in sorted(os.listdir(os.path.join(d, 'lifecycles', sub))):
            lab = f[:-8]; L = load(os.path.join(d, 'lifecycles', sub, f))
            L[['tc', 'T_hi', 'status', 'bytes', 'prefix']].to_parquet(os.path.join(c, f'{lab}_w3_lifecycles.parquet'))
            print(sub, lab, len(L), flush=True)


if __name__ == '__main__' and sys.argv[1:] == ['materialise']:
    materialise()
