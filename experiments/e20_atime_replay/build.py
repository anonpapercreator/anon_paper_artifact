"""e20 step 1: first-month (W1) lifecycles of the seven file systems with reads, and the time of every user read close.

Same construction as e18/build.py (and e13/classes.py steps 1 and 2). Adds a second file per file system with one row
per user read close that falls after the lifecycle's creation and before its end: lifecycle index and time.
The lifecycle table must equal the e18 table (checked on row count, bytes and read counts).

usage: python3 build.py OUTDIR E18_CACHE
"""
import os, sys, time
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'e10_multi_fs')); sys.path.insert(0, os.path.join(HERE, '..', 'e13_lifecycle_classes'))
import pipeline as P      # noqa: E402  (T0, T1 are W1 by default)
import classes as C13     # noqa: E402

D = 'RAW_EXTRACTS/w1_completed'
FS = ['A', 'D', 'E', 'F', 'G', 'H', 'I']
out, e18 = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
for fs in FS:
    t0 = time.time(); fl = os.path.join(out, f'{fs}_lifecycles.parquet'); fr = os.path.join(out, f'{fs}_reads.parquet')
    if os.path.exists(fl) and os.path.exists(fr):
        print(fs, 'exists', flush=True); continue
    A, dropped, nfiles, nrec = C13.load(os.path.join(D, fs))
    rc = A['ev'] == 4
    R = pd.DataFrame({'key': A['key'][rc], 't': A['t'][rc], 'user': A['node'][rc]})
    del A['node']
    nonrc = {k: A.pop(k)[~rc] for k in ('t', 'key', 'ev', 'size', 'nlink', 'prefix')}; del rc, A
    L = P.lifecycles(nonrc); del nonrc
    L['end'] = np.where(L.status == 'death', L.td, np.where(L.status == 'reuse', L.tlast, P.T1))
    L['lid'] = np.arange(len(L))
    Ru = R[R.user].sort_values('t', kind='mergesort'); del R
    Ls = L[['key', 'tc', 'end', 'lid']].sort_values('tc', kind='mergesort')
    J = pd.merge_asof(Ru, Ls, left_on='t', right_on='tc', by='key', direction='backward', allow_exact_matches=False)
    J = J[J.lid.notna() & (J.t < J.end)]
    lid = J.lid.astype(np.int64).to_numpy(); tr = J.t.to_numpy(); del J, Ru, Ls
    L['nread'] = np.bincount(lid, minlength=len(L))
    X = L[['tc', 'td', 'tlast', 'T_lo', 'T_hi', 'status', 'bytes', 'prefix', 'nread']]
    # check against e18
    e = pd.read_parquet(os.path.join(e18, f'{fs}_lifecycles_reads.parquet'), columns=['tc', 'bytes', 'nread'])
    ok = len(e) == len(X) and np.isclose(e.bytes.sum(), X.bytes.sum()) and int(e.nread.sum()) == int(X.nread.sum()) \
        and np.array_equal(e.nread.to_numpy(), X.nread.to_numpy()) and np.array_equal(e.tc.to_numpy(), X.tc.to_numpy())
    if os.environ.get('HSM_LINKS', '0') == '1':   # e15 Amendment 3: e18 was built without the link rule
        ok = len(X) == len(pd.read_parquet(os.path.join(os.environ['E10_RES'], f"{fs.upper()}_lifecycles.parquet"), columns=['tc']))
        print(fs, len(X), 'reads', len(lid), 'CHECK vs e10 (links) row count', 'PASS' if ok else 'FAIL', f'{time.time() - t0:.0f}s', flush=True)
    else:
        print(fs, len(X), 'reads', len(lid), 'CHECK vs e18', 'PASS' if ok else 'FAIL', f'{time.time() - t0:.0f}s', flush=True)
    if not ok: sys.exit('differs from the reference lifecycles')
    X.to_parquet(fl)
    o = np.lexsort((tr, lid))
    pd.DataFrame({'lid': lid[o], 't': tr[o]}).to_parquet(fr)
    del L, X, lid, tr
