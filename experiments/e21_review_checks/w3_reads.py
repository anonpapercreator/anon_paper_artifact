"""e21: registered secondary measure 2 of e15 (ANALYSIS_PLAN.md Section 8), computed on December 26, 2026,
after the review of v6 found that it had not been reported.

"Read-before-deletion shares (e13 definitions) for W3, if the extracts include read closes."
The W3 extracts (October 21 to November 19, 2026, with the 31-day lookback of amendment 1) include read
closes. This script applies the e13 definitions (e13_lifecycle_classes/classes.py, steps 2 and 3) to them:
a file counts as read if a read close from a user node falls between its creation and the end of its
lifecycle; every file deleted at an age of up to 28 days with an unlink record is classified. The lifecycles
are built by the registered e10 pipeline without the rule for hard links, as for the registered W3 tests,
and their number must equal the e15 outcome file of the same file system. The per-file-system deaths are
written in the e13 format, and e13 pooled.py gives the pooled shares and their 95% intervals (joint cluster
bootstrap over (file system, tree), 400 replicates, seed 13).

usage: w3_reads.py W3_EXTRACT_DIR LABEL E15_OUTCOMES_JSON OUTDIR
"""
import json, os, sys, time
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'e10_multi_fs'))
sys.path.insert(0, os.path.join(HERE, '..', 'e13_lifecycle_classes'))
import pipeline as P      # noqa: E402
import classes as C13     # noqa: E402

assert os.environ.get('HSM_LINKS', '0') != '1', 'run without the rule for hard links, as registered'
inp, label, e15out, out = sys.argv[1:5]
os.makedirs(out, exist_ok=True); t0 = time.time()
P.T0, P.T1 = pd.Timestamp('2026-10-21').timestamp(), pd.Timestamp('2026-11-20').timestamp()
DAY = 86400
A, dropped, nfiles, nrec = C13.load(inp)
rc = A['ev'] == 4
R = pd.DataFrame({'key': A['key'][rc], 't': A['t'][rc], 'user': A['node'][rc]}); del A['node']
nonrc = {k: A.pop(k)[~rc] for k in ('t', 'key', 'ev', 'size', 'nlink', 'prefix')}; del rc, A
L = P.lifecycles(nonrc); del nonrc
ref = json.load(open(e15out))['lifecycles']
if len(L) != ref: sys.exit(f'{label}: {len(L)} lifecycles, e15 has {ref}: stop')
L['end'] = np.where(L.status == 'death', L.td, np.where(L.status == 'reuse', L.tlast, P.T1))
L['lid'] = np.arange(len(L))
Ru = R[R.user].sort_values('t', kind='mergesort'); Ls = L[['key', 'tc', 'end', 'lid']].sort_values('tc', kind='mergesort')
J = pd.merge_asof(Ru, Ls, left_on='t', right_on='tc', by='key', direction='backward', allow_exact_matches=False)
J = J[J.lid.notna() & (J.t < J.end)]
L['nread'] = np.bincount(J.lid.astype(np.int64).to_numpy(), minlength=len(L))
D = L[(L.status == 'death') & ((L.td - L.tc) <= 28 * DAY)]
D[['tc', 'td', 'bytes', 'prefix', 'nread']].to_parquet(os.path.join(out, f'{label}_deaths_le28d.parquet'))
info = {'label': label, 'lifecycles': int(len(L)), 'matches_e15': True, 'rclose_in_window': int(len(R)),
        'rclose_user_nodes': int(R.user.sum()), 'rclose_assigned': int(len(J)), 'deaths_le_28d': int(len(D)),
        'TB_deleted_le_28d': float(D.bytes.sum() / 1e12), 'elapsed_s': round(time.time() - t0, 1)}
json.dump(info, open(os.path.join(out, f'{label}_info.json'), 'w'), indent=1)
print(json.dumps(info))
