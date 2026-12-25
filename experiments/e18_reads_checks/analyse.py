"""e18: checks of the e13 read shares (unregistered, requested by the internal review of December 23, 2026).

Pooled over the seven file systems of e13 (W1 completed), share of deleted files (by count) and deleted data (by volume)
that had at least one user-node read close during the life, per band of deletion age:
  E0  e13 definitions (observed unlink deaths at ages up to 28 days); reproduces e13 pooled_seven.json
  E1  window-edge correction: a death at age d is observed only for births before T1 - d; each death is weighted by
      1 / pi_fs(d), pi_fs(d) = share of the file system's window births made before T1 - d (Horvitz-Thompson)
  E2  inferred deletions added: inode-reuse lifecycles with T_hi <= 28 days, reads counted up to the last record,
      placed in the band of T_hi (E2hi) or of T_lo (E2lo)
  E3  read closes in audit files opened before the window (not extracted with reads): upper bound share / (1 - q_fs),
      q_fs = share of the file system's in-window records that lie in those files (e10 in_window_records.json),
      assuming that read closes fall in those files at the same rate as other records
Bands: <=30 min, 30 min to 6.5 h, 6.5 h to 1 d, 30 min to 1 d, 1 to 28 d, all <= 28 d.
Intervals: cluster bootstrap over (file system, directory tree), 400 replicates, seed 13 (E0, E1, E3 on the e13
clusters; E2 on the clusters of the enlarged set).

usage: python3 analyse.py CACHE OUT_JSON OUT_CSV
"""
import json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
cache, out_json, out_csv = sys.argv[1:4]
DAY, M, H = 86400.0, 60.0, 3600.0
T1 = pd.Timestamp('2026-09-27').timestamp()
FS = ['A', 'D', 'E', 'F', 'G', 'H', 'I']
LAB = dict(zip(FS, 'ADEFGHI'))
BANDS = [('all', -1, 28 * DAY), ('lt30m', -1, 30 * M), ('30m_6.5h', 30 * M, 6.5 * H), ('6.5h_1d', 6.5 * H, DAY),
         ('30m_1d', 30 * M, DAY), ('1d_28d', DAY, 28 * DAY)]
iw = json.load(open(os.path.join(HERE, '..', 'e10_multi_fs', 'results_completed', 'in_window_records.json')))
e13 = json.load(open(os.path.join(os.environ.get('E13_RES', os.path.join(HERE, '..', 'e13_lifecycle_classes', 'results_completed')), 'pooled_seven.json')))

parts = []; q = {}
for i, fs in enumerate(FS):
    L = pd.read_parquet(os.path.join(cache, f'{fs}_lifecycles_reads.parquet'))
    tcs = np.sort(L.tc.to_numpy())
    w = iw[fs.lower()]; q[fs] = w['in_window_from_lookback_dirs'] / (w['in_window_from_lookback_dirs'] + w['in_window_from_first_month_dirs'])
    st = L.status.astype(str).to_numpy()
    dead = (st == 'death') & ((L.td - L.tc).to_numpy() <= 28 * DAY)
    reuse = (st == 'reuse') & (L.T_hi.to_numpy() <= 28 * DAY)
    X = pd.DataFrame({'fsi': i, 'prefix': L.prefix.to_numpy(), 'bytes': L.bytes.to_numpy(), 'r1': (L.nread.to_numpy() > 0).astype(float),
                      'dead': dead, 'reuse': reuse,
                      'age': np.where(dead, (L.td - L.tc).to_numpy(), L.T_hi.to_numpy()),
                      'age_lo': np.where(dead, (L.td - L.tc).to_numpy(), L.T_lo.to_numpy())})
    X = X[dead | reuse].reset_index(drop=True)
    X['pi'] = np.searchsorted(tcs, T1 - X.age.to_numpy(), side='right') / len(tcs)   # births before T1 - d (count share)
    X['qf'] = q[fs]
    parts.append(X); print(fs, 'deaths', int(X.dead.sum()), 'reuse<=28d', int(X.reuse.sum()), 'q', round(q[fs], 4), flush=True)
X = pd.concat(parts, ignore_index=True); del parts
assert (X.pi[X.dead] > 0).all()


EDGES = np.array([30 * M, 6.5 * H, DAY, 28 * DAY])          # elementary bins: <=30m, (30m,6.5h], (6.5h,1d], (1d,28d]
COMB = {'all': [0, 1, 2, 3], 'lt30m': [0], '30m_6.5h': [1], '6.5h_1d': [2], '30m_1d': [1, 2], '1d_28d': [3]}
_bin = {}


def shares(age, r1, w, m):
    key = id(age)
    if key not in _bin:
        _bin[key] = np.searchsorted(EDGES, age, side='left')   # age <= 30m -> 0, ..., (1d, 28d] -> 3, > 28d -> 4
    bi = np.where(m, _bin[key], 4)
    num = np.bincount(bi, w * r1, 5)[:4]; den = np.bincount(bi, w, 5)[:4]
    return {nm: (float(num[ix].sum() / den[ix].sum()) if den[ix].sum() > 0 else np.nan) for nm, ix in COMB.items()}


by = X.bytes.to_numpy(); r1 = X.r1.to_numpy(); age = X.age.to_numpy(); agelo = X.age_lo.to_numpy()
dead = X.dead.to_numpy(); allm = dead | X.reuse.to_numpy(); ipw = 1.0 / X.pi.to_numpy(); r1q = r1 / (1 - X.qf.to_numpy())   # bound on the share, not a probability per file


def all_estimates(wc):
    """wc: per-file cluster weight. Returns {estimator: {weighting: {band: share}}}."""
    o = {}
    for wn, base in (('count', wc), ('bytes', wc * by)):
        o.setdefault('E0', {})[wn] = shares(age, r1, base, dead)
        o.setdefault('E1', {})[wn] = shares(age, r1, base * ipw, dead)
        o.setdefault('E3', {})[wn] = shares(age, r1q, base, dead)
        o.setdefault('E2hi', {})[wn] = shares(age, r1, base, allm)
        o.setdefault('E2lo', {})[wn] = shares(agelo, r1, base, allm)
    return o


point = all_estimates(np.ones(len(X)))
chk = {wn: {b: [point['E0'][wn][b], e13['R1_share'][wn][b]] for b in ('all', 'lt30m', '30m_1d', '1d_28d')} for wn in ('count', 'bytes')}
print('E0 vs e13', json.dumps(chk), flush=True)

# bootstrap A: e13 clusters (deaths only), the e13 draws; bootstrap B: clusters of deaths and inferred deletions
D = X[dead]
clA_d = np.unique(np.c_[D.fsi.to_numpy().astype(np.uint64), D.prefix.to_numpy()], axis=0, return_inverse=True)[1].ravel()
NA = int(clA_d.max() + 1); clA = np.full(len(X), -1); clA[np.flatnonzero(dead)] = clA_d
clB = np.unique(np.c_[X.fsi.to_numpy().astype(np.uint64), X.prefix.to_numpy()], axis=0, return_inverse=True)[1].ravel(); NB = int(clB.max() + 1)
rA = np.random.default_rng(13); rB = np.random.default_rng(1318); reps = []
for r in range(400):
    mA = rA.multinomial(NA, np.full(NA, 1 / NA)).astype(float); wA = np.where(clA >= 0, mA[np.maximum(clA, 0)], 0.0)
    mB = rB.multinomial(NB, np.full(NB, 1 / NB)).astype(float); wB = mB[clB]
    eA = all_estimates(wA); eB = all_estimates(wB)
    reps.append({k: (eB[k] if k.startswith('E2') else eA[k]) for k in eA})
ci = {k: {wn: {b: [float(np.nanpercentile([x[k][wn][b] for x in reps], 2.5)), float(np.nanpercentile([x[k][wn][b] for x in reps], 97.5))]
                   for b, _, _ in BANDS} for wn in ('count', 'bytes')} for k in point}
chk_ci = {wn: {b: [ci['E0'][wn][b], e13['R1_share_ci95'][wn][b]] for b in ('all', 'lt30m', '30m_1d', '1d_28d')} for wn in ('count', 'bytes')}
print('E0 CI vs e13', json.dumps(chk_ci), flush=True)
sizes = {b: {'deaths': int((dead & (age > lo) & (age <= hi)).sum()), 'TB': float(by[dead & (age > lo) & (age <= hi)].sum() / 1e12),
             'inferred': int((~dead & (age > lo) & (age <= hi)).sum()), 'inferred_TB': float(by[~dead & (age > lo) & (age <= hi)].sum() / 1e12)}
         for b, lo, hi in BANDS}
json.dump({'point': point, 'ci95': ci, 'q_lookback_share': {LAB[k]: v for k, v in q.items()}, 'band_sizes': sizes,
           'checks': {'point_vs_e13': chk, 'ci_vs_e13': chk_ci}}, open(out_json, 'w'), indent=1, default=float)
rows = [[k, wn, b, point[k][wn][b], ci[k][wn][b][0], ci[k][wn][b][1]] for k in point for wn in ('count', 'bytes') for b, _, _ in BANDS]
pd.DataFrame(rows, columns=['estimator', 'weight', 'band', 'share', 'lo95', 'hi95']).to_csv(out_csv, index=False)
print(pd.DataFrame(rows, columns=['estimator', 'weight', 'band', 'share', 'lo95', 'hi95']).round(4).to_string(index=False))
print('sizes', json.dumps(sizes))
