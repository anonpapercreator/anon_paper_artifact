"""e17 independent check (W3): recomputes, with separate code (pandas merge_asof on the raw policy log, no cells),
the pooled mean-wait ratio by volume over A and D to I and the volume-weighted 95th and 99th percentiles of
the delay to selection of copied data under the logged runs.

usage: python3 check_w3.py W3_JSON CACHE_DIR
"""
import json, os, re, sys
import numpy as np, pandas as pd

ref = json.load(open(sys.argv[1])); cache = sys.argv[2]
PL = 'data/policy_log'
T0 = pd.Timestamp('2026-10-21', tz='UTC'); T1 = pd.Timestamp('2026-11-20', tz='UTC')
FS = {'A': 'A', 'D': 'D', 'E': 'E', 'F': 'F', 'G': 'G', 'H': 'H', 'I': 'I'}
pat = re.compile(r"(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d+ .*?[Pp]olicy '?([A-Za-z0-9]+)_migrate_policy'? submitted")
pat2 = re.compile(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d+ .*"policy_name":"([A-Za-z0-9]+)_migrate_policy".*No records submitted')
rows = []
for f in ('policy_log.txt', 'policy_log_20260930_20261221.txt'):
    for line in open(os.path.join(PL, f), errors='replace'):
        m = pat.search(line) or pat2.search(line)
        if m: rows.append((pd.Timestamp(m.group(1)).tz_localize('UTC'), m.group(2).upper()))
runs = pd.DataFrame(rows, columns=['t', 'fs']).drop_duplicates()
runs['t'] = runs.t.astype('datetime64[ns, UTC]')
num = den = 0.0; parts = []
for lab, fs in FS.items():
    r = runs[runs.fs == fs].t.sort_values().reset_index(drop=True)
    rw = r[(r >= T0) & (r < T1)]
    P = rw.diff().dropna().dt.total_seconds().to_numpy(); EW = (P ** 2).mean() / (2 * P.mean())
    cut = min((T1 - T0).total_seconds() - 1800 - 6.5 * 3600, (rw.max() - T0).total_seconds() - 1800) + T0.timestamp()
    L = pd.read_parquet(os.path.join(cache, f'{lab}_w3_lifecycles.parquet'))
    L = L[L.tc <= cut].copy()
    L['due'] = pd.to_datetime(L.tc + 1800, unit='s', utc=True).astype('datetime64[ns, UTC]')
    L = pd.merge_asof(L.sort_values('due'), pd.DataFrame({'run': r}), left_on='due', right_on='run', direction='forward')
    rs = L.run.astype('int64').to_numpy() / 1e9
    wait = rs - (L.tc.to_numpy() + 1800)
    num += (L.bytes.to_numpy() * wait).sum(); den += L.bytes.sum() * EW
    death = np.where(L.status == 'censored', np.inf, L.tc + L.T_hi)
    cp = death > rs
    parts.append(pd.DataFrame({'d': ((rs - L.tc.to_numpy()) / 3600)[cp], 'b': L.bytes.to_numpy()[cp]}))
D = pd.concat(parts).sort_values('d', kind='mergesort'); cw = (D.b.cumsum() / D.b.sum()).to_numpy(); dd = D.d.to_numpy()
out = {'wait_ratio_bytes_pooled': [num / den, ref['units']['pooled']['point']['wait_ratio_bytes']],
       'delay_p95_p99_h': [[float(dd[np.searchsorted(cw, 0.95)]), float(dd[np.searchsorted(cw, 0.99)])],
                           ref['tail']['logged_A_D_to_I']['delay_h_p50_p95_p99_max'][1:3]]}
print(json.dumps(out, indent=1))
