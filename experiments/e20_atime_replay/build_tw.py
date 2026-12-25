"""e20 step 3: time of the last close after writing (WCLOSE) of each first-month lifecycle, file systems A to I.

DMF copies a selected file only if it does not change before the copy (otherwise the copy fails with 0x80C1000E,
file modification time mismatch; e19). A file therefore cannot be protected before its last write. This script
rebuilds the e10 lifecycles of the completed first month exactly as e10/pipeline.py (load, lifecycles) and assigns
each WCLOSE record to the lifecycle of its inode that was created at or before it and had not ended. Output per file
system: `tw` (last WCLOSE time) and `tw1` (first WCLOSE time), each the creation time if there is none, in the row order of the e10
parquet, which the script checks (row count, creation times, bytes).

usage: python3 build_tw.py OUTDIR
"""
import os, sys, time
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'e10_multi_fs'))
import pipeline as P   # noqa: E402

D = 'RAW_EXTRACTS/w1c'; RES = os.environ.get('E10_RES', os.path.join(HERE, '..', 'e10_multi_fs', 'results_completed'))
FS = {'A': 'A', 'B': 'B', 'C': 'C', 'D': 'D', 'E': 'E', 'F': 'F',
      'G': 'G', 'H': 'H', 'I': 'I'}
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
for d, fs in FS.items():
    t0 = time.time(); f = os.path.join(out, f'{fs}_tw.parquet')
    if os.path.exists(f):
        print(fs, 'exists', flush=True); continue
    A, ndup, nfiles, nrec = P.load(os.path.join(D, d))
    w = A['ev'] == 1
    W = pd.DataFrame({'key': A['key'][w], 't': A['t'][w]}).sort_values('t', kind='mergesort'); del w
    L = P.lifecycles(A); del A
    E = pd.read_parquet(os.path.join(RES, f'{fs}_lifecycles.parquet'), columns=['tc', 'bytes'])
    ok = len(E) == len(L) and np.array_equal(E.tc.to_numpy(), L.tc.to_numpy()) and np.allclose(E.bytes.to_numpy(), L.bytes.to_numpy())
    if not ok: sys.exit(f'{fs}: lifecycles differ from e10')
    end = np.where(L.status == 'death', L.td, np.where(L.status == 'reuse', L.tnext, np.inf))
    Ls = pd.DataFrame({'key': L.key.to_numpy(), 'tc': L.tc.to_numpy(), 'end': end, 'lid': np.arange(len(L))}).sort_values('tc', kind='mergesort')
    J = pd.merge_asof(W, Ls, left_on='t', right_on='tc', by='key', direction='backward', allow_exact_matches=True)
    J = J[J.lid.notna() & (J.t <= J.end)]
    tw = L.tc.to_numpy().copy(); tw1 = np.full(len(L), np.inf)
    np.maximum.at(tw, J.lid.astype(np.int64).to_numpy(), J.t.to_numpy())
    np.minimum.at(tw1, J.lid.astype(np.int64).to_numpy(), J.t.to_numpy())
    tw1 = np.where(np.isfinite(tw1), tw1, L.tc.to_numpy())
    pd.DataFrame({'tw': tw, 'tw1': tw1}).to_parquet(f)
    dt = tw - L.tc.to_numpy(); b = L.bytes.to_numpy()
    print(fs, len(L), 'WCLOSE matched', len(J), 'of', len(W), 'share of bytes written >30 min after create %.4f' % (b[dt > 1800].sum() / b.sum()),
          f'{time.time() - t0:.0f}s', flush=True)
    del L, W, J, Ls, E
