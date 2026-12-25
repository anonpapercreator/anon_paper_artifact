"""e17 independent check (W1): recomputes, with separate code (pandas merge_asof, per-file weights, no cells),
the pooled mean-wait ratio by volume, its tree x day bootstrap interval with the same draws, and the
volume-weighted 95th and 99th percentiles of the delay to selection under the logged runs.

usage: python3 check_w1.py W1_JSON
"""
import glob, json, os, re, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.environ.get('E10_RES', os.path.join(HERE, '..', 'e10_multi_fs', 'results_completed'))
LOG = 'data/policy_log/policy_log.txt'
T0 = pd.Timestamp('2026-08-28', tz='UTC'); T1 = T0 + pd.Timedelta(days=30)
LAB = {'A': 'A', 'B': 'B', 'C': 'C', 'D': 'D', 'E': 'E', 'F': 'F', 'G': 'G', 'H': 'H', 'I': 'I'}
ref = json.load(open(sys.argv[1]))

rows = []
pat = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d+ .*?[Pp]olicy '?([A-Za-z0-9]+)_migrate_policy'? submitted")
pat2 = re.compile(r'^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d+ .*"policy_name":"([A-Za-z0-9]+)_migrate_policy".*No records submitted')
for line in open(LOG):
    m = pat.search(line) or pat2.search(line)
    if m: rows.append((pd.Timestamp(m.group(1), tz='UTC'), m.group(2).upper()))
runs = pd.DataFrame(rows, columns=['t', 'fs']).drop_duplicates()
runs['t'] = runs.t.astype('datetime64[ns, UTC]')

frames = []; fsi = 0
for f in sorted(glob.glob(os.path.join(RES, '*_lifecycles.parquet'))):
    fs = os.path.basename(f).split('_')[0]
    if fs not in LAB: continue
    lab = LAB[fs]
    L = pd.read_parquet(f, columns=['tc', 'T_hi', 'status', 'bytes', 'prefix'])
    L['fsi'] = fsi; fsi += 1
    r = runs[runs.fs == lab].t.sort_values()
    rw = r[(r >= T0) & (r < T1)]
    P = rw.diff().dropna().dt.total_seconds().to_numpy()
    EW = (P ** 2).mean() / (2 * P.mean())
    cut = min((T1 - T0).total_seconds() - 1800 - 6 * 3600, (rw.max() - T0).total_seconds() - 1800) + T0.timestamp()
    L = L[L.tc <= cut].copy()
    L['due'] = pd.to_datetime(L.tc + 1800, unit='s', utc=True).astype('datetime64[ns, UTC]')
    L = L.sort_values('due')
    L = pd.merge_asof(L, pd.DataFrame({'run': r.to_numpy()}).sort_values('run'), left_on='due', right_on='run', direction='forward')
    L['wait'] = (L.run - L.due).dt.total_seconds()
    L['EW'] = EW
    L['death'] = np.where(L.status == 'censored', np.inf, L.tc + L.T_hi)
    L['copied'] = L.death > L.run.astype('int64') / 1e9
    L['delay_h'] = (L.run.astype('int64') / 1e9 - L.tc) / 3600
    frames.append(L[['fsi', 'prefix', 'tc', 'bytes', 'wait', 'EW', 'copied', 'delay_h']])
D = pd.concat(frames, ignore_index=True); del frames
ratio = (D.bytes * D.wait).sum() / (D.bytes * D.EW).sum()
C = D[D.copied].sort_values('delay_h'); cw = C.bytes.cumsum() / C.bytes.sum()
p95 = C.delay_h.to_numpy()[np.searchsorted(cw.to_numpy(), 0.95)]; p99 = C.delay_h.to_numpy()[np.searchsorted(cw.to_numpy(), 0.99)]

# same draws as analyse_w1.py: clusters over all W1 lifecycles of the nine (pooled.py order), days 0..29
allL = pd.concat([pd.read_parquet(f, columns=['prefix']).assign(fsi=i) for i, f in enumerate(
    [f for f in sorted(glob.glob(os.path.join(RES, '*_lifecycles.parquet'))) if os.path.basename(f).split('_')[0] in LAB])], ignore_index=True)
cl_all = allL.fsi.to_numpy().astype(np.uint64) << np.uint64(48) ^ allL.prefix.to_numpy()
uniq = np.unique(cl_all); NP = len(uniq); del allL, cl_all
pid = np.searchsorted(uniq, D.fsi.to_numpy().astype(np.uint64) << np.uint64(48) ^ D.prefix.to_numpy())
day = np.clip(((D.tc.to_numpy() - T0.timestamp()) // 86400).astype(int), 0, 29)
bw = (D.bytes * D.wait).to_numpy(); be = (D.bytes * D.EW).to_numpy()
rt = np.random.default_rng(11); rd = np.random.default_rng(1101); r3 = np.random.default_rng(1103)
bs = []
for r in range(ref['reps']):
    mt = rt.multinomial(NP, np.full(NP, 1 / NP)).astype(float)
    dw = rd.multinomial(30, np.full(30, 1 / 30)).astype(float)
    s = r3.integers(0, 30, 10)                      # keep the 3-day generator in step (not used here)
    w = mt[pid] * dw[day]; bs.append((bw * w).sum() / (be * w).sum())
ci = [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]
out = {'wait_ratio_bytes': [float(ratio), ref['point']['wait_ratio_bytes']],
       'wait_ratio_bytes_tree_day_ci': [ci, ref['ci95']['tree_day']['wait_ratio_bytes']],
       'delay_p95_p99_h': [[float(p95), float(p99)], ref['tail']['logged']['delay_h_p50_p95_p99_max'][1:3]]}
print(json.dumps(out, indent=1))
