"""e19 follow-up: bytes written per day by successful copy requests (library-server logs, tape_daily.py on the DMF
host) against the replay's copied bytes per day (e12 replay fraction copied by volume times bytes written), first
month (August 28 to September 26, 2026, by UTC day of copy completion), file systems A to I.

usage: python3 tape_vs_replay.py TAPE_W1.tsv.gz OUT.csv
"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.join(HERE, '..')
LAB = {'A': 'A', 'B': 'B', 'C': 'C', 'D': 'D', 'E': 'E', 'F': 'F', 'G': 'G', 'H': 'H', 'I': 'I'}
T = pd.read_csv(sys.argv[1], sep='\t', dtype={'mount': str})
T['fs'] = T.mount.fillna('').str.replace('/gpfs/', '', regex=False).str.upper()
W = T[(T.day >= '2026-08-28') & (T.day <= '2026-09-26')]; nd = W.day.nunique(); assert nd == 30
print('TB/day, all file systems, by copy group and kind:\n', W.groupby(['group', 'kind']).bytes_moved.sum().div(1e12 * nd).round(3))
f = W[W.kind == 'file']; per = f[f.fs.isin(LAB)].groupby(['fs', 'group']).bytes_moved.sum().unstack().div(1e12 * nd)
e12 = json.load(open(os.environ.get('E12_JSON', os.path.join(EXP, 'e12_trace_replay', 'e12_replay_all_completed.json'))))['units']
rows = []
for fs, lab in LAB.items():
    r = json.load(open(os.path.join(os.environ.get('E10_RES', os.path.join(EXP, 'e10_multi_fs', 'results_completed')), f'{fs}_results.json')))
    C = e12[lab]['ACT']['C_bytes']['replay']; pred = C * r['TB_written'] / 30
    rows.append(dict(fs=lab, TB_written_day=r['TB_written'] / 30, C_replay=C, pred_TB_day=pred, t1a=per.loc[fs, 't1a'],
                     t1b=per.loc[fs, 't1b'], zw=per.loc[fs, 'zw'], ratio_t1a=per.loc[fs, 't1a'] / pred))
R = pd.DataFrame(rows); s = R[['TB_written_day', 'pred_TB_day', 't1a', 't1b', 'zw']].sum()
print(R.round(3).to_string(index=False))
print('pooled: predicted %.3f TB/day, t1a %.3f, t1b %.3f, zw %.3f, t1a / predicted %.4f' % (s.pred_TB_day, s.t1a, s.t1b, s.zw, s.t1a / s.pred_TB_day))
R.to_csv(sys.argv[2], index=False)
