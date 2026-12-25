"""e18 step 1: lifecycles of the completed first month (W1) with their read closes, for the seven file systems of e13.
Builds the lifecycles and assigns read closes exactly as e13/classes.py (steps 1 and 2) and saves, per file system,
every lifecycle with its status, so that the e18 analysis can also use the inferred deletions (inode reuse) and the
birth times of all files. The deaths at ages up to 28 days must equal the e13 parquet.

usage: python3 build.py OUTDIR
"""
import os, sys, time
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'e10_multi_fs')); sys.path.insert(0, os.path.join(HERE, '..', 'e13_lifecycle_classes'))
import pipeline as P      # noqa: E402  (T0, T1 are W1 by default)
import classes as C13     # noqa: E402

DAY = 86400.0
D = 'RAW_EXTRACTS/w1_completed'; E13 = os.environ.get('E13_RES', os.path.join(HERE, '..', 'e13_lifecycle_classes', 'results_completed'))
FS = ['A', 'D', 'E', 'F', 'G', 'H', 'I']
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
for fs in FS:
    t0 = time.time(); f = os.path.join(out, f'{fs}_lifecycles_reads.parquet')
    if os.path.exists(f):
        print(fs, 'exists'); continue
    A, dropped, nfiles, nrec = C13.load(os.path.join(D, fs))
    rc = A['ev'] == 4
    R = pd.DataFrame({'key': A['key'][rc], 't': A['t'][rc], 'user': A['node'][rc]})
    del A['node']
    nonrc = {k: A.pop(k)[~rc] for k in ('t', 'key', 'ev', 'size', 'nlink', 'prefix')}; del rc, A
    L = P.lifecycles(nonrc); del nonrc
    L['end'] = np.where(L.status == 'death', L.td, np.where(L.status == 'reuse', L.tlast, P.T1))
    L['lid'] = np.arange(len(L))
    Ru = R[R.user].sort_values('t', kind='mergesort'); Ls = L[['key', 'tc', 'end', 'lid']].sort_values('tc', kind='mergesort')
    J = pd.merge_asof(Ru, Ls, left_on='t', right_on='tc', by='key', direction='backward', allow_exact_matches=False)
    J = J[J.lid.notna() & (J.t < J.end)]
    L['nread'] = np.bincount(J.lid.astype(np.int64).to_numpy(), minlength=len(L))
    X = L[['tc', 'td', 'tlast', 'T_lo', 'T_hi', 'status', 'bytes', 'prefix', 'nread']]
    X.to_parquet(f)
    # check against e13: deaths at ages up to 28 days, their bytes and read counts
    e = pd.read_parquet(os.path.join(E13, f'{fs}_deaths_le28d.parquet'), columns=['tc', 'bytes', 'nread'])
    d = X[(X.status == 'death') & ((X.td - X.tc) <= 28 * DAY)]
    ok = (len(d) == len(e)) and np.isclose(d.bytes.sum(), e.bytes.sum()) and int(d.nread.sum()) == int(e.nread.sum()) \
        and int((d.nread > 0).sum()) == int((e.nread > 0).sum())
    print(fs, len(X), 'deaths<=28d', len(d), 'e13', len(e), 'CHECK', 'PASS' if ok else 'FAIL', f'{time.time() - t0:.0f}s', flush=True)
    if not ok: sys.exit('differs from e13')
