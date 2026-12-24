"""e17 step 1: W3 lifecycles (October 21 to November 19, 2026) for file systems A to I, built exactly as in
e15/evaluate.py (e13 loader, RCLOSE records removed, e10 lifecycle code with T0, T1 set to W3), saved so that
the later e17 steps do not reload the raw extracts.

usage: python3 build_w3.py OUTDIR
"""
import os, sys, time
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'e10_multi_fs'))
sys.path.insert(0, os.path.join(HERE, '..', 'e13_lifecycle_classes'))
import pipeline as P          # noqa: E402
import classes as C13         # noqa: E402

T0 = pd.Timestamp('2026-10-21').timestamp(); T1 = pd.Timestamp('2026-11-20').timestamp()
P.T0, P.T1 = T0, T1
D = 'RAW_EXTRACTS/w3'
FS = [('A', 'A', 'A'), ('B', 'B', 'B'), ('C', 'C', 'C'), ('D', 'D', 'D'),
      ('E', 'E', 'E'), ('F', 'F', 'F'), ('G', 'G', 'G'), ('H', 'H', 'H'),
      ('I', 'I', 'I')]

out = sys.argv[1]; os.makedirs(out, exist_ok=True)
for lab, fs, d in FS:
    t0 = time.time(); f = os.path.join(out, f'{lab}_w3_lifecycles.parquet')
    if os.path.exists(f):
        print(lab, 'exists', flush=True); continue
    A, dropped, nfiles, nrec = C13.load(os.path.join(D, d))
    rc = A['ev'] == 4
    L = P.lifecycles({k: A.pop(k)[~rc] for k in ('t', 'key', 'ev', 'size', 'nlink', 'prefix')}); del A
    L[['tc', 'T_hi', 'status', 'bytes', 'prefix']].to_parquet(f)
    print(lab, fs, len(L), f'{L.bytes.sum() / 1e12:.2f} TB', f'{time.time() - t0:.0f}s', flush=True)
    del L
