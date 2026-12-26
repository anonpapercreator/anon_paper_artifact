"""e21: hourly and 2-hourly runs on A to I when each run takes r minutes and the next run is scheduled from
its end (Section 5.3: p + r replaces p, for the 6-hour baseline as well). The observation-period survival
curves by volume (e10, rule for hard links), pooled by bytes written. r = 18 min reproduces the 3.08-fold
reduction of v6; r = 45 min is the longest time in the running state in the two released job-poll files.

usage: run_duration.py E10_RESULTS_COMPLETED_LINKS OUT_JSON
"""
import importlib.util, json, os, sys
import pandas as pd
E = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'e10_multi_fs')
spec = importlib.util.spec_from_file_location('pl', os.path.join(E, 'pipeline.py'))
pl = importlib.util.module_from_spec(spec); spec.loader.exec_module(pl)
res, out = sys.argv[1:3]; H = 3600.0
FS = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I']
S = {}
for fs in FS:
    L = pd.read_parquet(os.path.join(res, f'{fs}_lifecycles.parquet'), columns=['T_hi', 'status', 'bytes'])
    km = pl.KM(L.T_hi.to_numpy(), (L.status != 'censored').to_numpy().astype(float))
    S[fs] = (km.S(L.bytes.to_numpy()), float(L.bytes.sum()))
def pooled(p0, p1):
    v0 = v1 = c0 = c1 = 0.0
    for s, w in S.values():
        a0, b0 = pl.CV(s, 1800, p0); a1, b1 = pl.CV(s, 1800, p1)
        v0 += w * b0; v1 += w * b1; c0 += w * a0; c1 += w * a1
    return v0 / v1, 100 * (c1 / c0 - 1)
R = {}
for r in (0, 18, 45):
    rr = r * 60.0
    h, dc = pooled(6 * H + rr, H + rr); two, dc2 = pooled(6 * H + rr, 2 * H + rr)
    R[f'r_{r}_min'] = {'hourly_reduction': h, 'hourly_added_writes_pct': dc, 'two_hourly_reduction': two, 'two_hourly_added_writes_pct': dc2}
json.dump(R, open(out, 'w'), indent=1); print(json.dumps(R, indent=1))
