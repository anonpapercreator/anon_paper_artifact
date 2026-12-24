"""Independent check of the e12 replay on a random sample of file system A: a scalar loop over
files and runs, written separately from the vectorised code, on the actual schedule."""
import re, sys, bisect, random, json
import pandas as pd
T0 = pd.Timestamp('2026-08-28').timestamp(); T1 = pd.Timestamp('2026-09-27').timestamp(); A = 1800.0
runs = []
for l in open(sys.argv[2]):
    if ' A_migrate_policy submitted' in l or '"policy_name":"A_migrate_policy"' in l:
        runs.append(pd.Timestamp(l[:19]).timestamp())
runs = sorted(set(runs))
L = pd.read_parquet(sys.argv[1], columns=['tc', 'status', 'T_hi', 'bytes'])
win_runs = [r for r in runs if T0 <= r < T1]
cut = min(T1 - A - 6 * 3600, max(win_runs) - A)
idx = [i for i in range(len(L)) if L.tc.iat[i] <= cut]
random.seed(5); S = random.sample(idx, 200000)
sb = scb = sbu = 0.0; n = nc = nu = 0.0
for i in S:
    tc = L.tc.iat[i]; b = L.bytes.iat[i]
    death = float('inf') if L.status.iat[i] == 'censored' else tc + L.T_hi.iat[i]
    c = None
    for r in runs:                     # first run at or after the due time, by linear scan
        if r >= tc + A: c = r; break
    copied = death > c; u = (min(death, c) - tc) / 3600
    sb += b; scb += b * copied; sbu += b * u; n += 1; nc += copied; nu += u
print(json.dumps({'sample': len(S), 'C_bytes': scb / sb, 'V_h_bytes': sbu / sb, 'C_count': nc / n, 'V_h_count': nu / n}))
# vectorised computation on the same sample, using the e12 replay logic
import numpy as np
tc = L.tc.to_numpy()[S]; b = L.bytes.to_numpy()[S]
death = np.where(L.status.to_numpy()[S] == 'censored', np.inf, tc + L.T_hi.to_numpy()[S])
R = np.array(runs); c = R[np.searchsorted(R, tc + A, side='left')]
cp = death > c; u = (np.minimum(death, c) - tc) / 3600
print(json.dumps({'vectorised_C_bytes': float((b * cp).sum() / b.sum()), 'vectorised_V_h_bytes': float((b * u).sum() / b.sum()),
                  'vectorised_C_count': float(cp.mean()), 'vectorised_V_h_count': float(u.mean())}))
