"""e19 follow-up, post-change month: bytes written per day by successful copy requests (library-server logs,
tape_daily.py on the DMF host) against the replay's copied bytes per day, W3 (October 21 to November 19, 2026, by UTC
day of copy completion), file systems A to I.

Prediction per file system: e15 evaluate.py, logged 4-hour runs (act): fraction copied by volume C_bytes times the
bytes of the lifecycles replayed (TB_replayed), divided by the days from 2026-10-21 00:00 UTC to the birth cutoff.
Same method as tape_vs_replay.py for the first month.

usage: python3 tape_vs_replay_w3.py TAPE_W3.tsv.gz OUT.csv
"""
import json, os, sys
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.join(HERE, '..')
LAB = {'A': 'A', 'B': 'B', 'C': 'C', 'D': 'D', 'E': 'E', 'F': 'F', 'G': 'G', 'H': 'H', 'I': 'I'}
T0 = pd.Timestamp('2026-10-21')
T = pd.read_csv(sys.argv[1], sep='\t', dtype={'mount': str})
T['fs'] = T.mount.fillna('').str.replace('/gpfs/', '', regex=False).str.upper()
W = T[(T.day >= '2026-10-21') & (T.day <= '2026-11-19')]; nd = W.day.nunique(); assert nd == 30, nd
print('TB/day, all file systems, by copy group and kind:\n', W.groupby(['group', 'kind']).bytes_moved.sum().div(1e12 * nd).round(3))
f = W[W.kind == 'file']; per = f[f.fs.isin(LAB)].groupby(['fs', 'group']).bytes_moved.sum().unstack().div(1e12 * nd)
rows = []
for fs, lab in LAB.items():
    o = json.load(open(os.path.join(EXP, 'e15_interval_change_eval', 'results_eval', f'{lab}_outcomes.json')))
    assert o['fs'] == fs
    days = (pd.Timestamp(o['birth_cutoff_utc']) - T0).total_seconds() / 86400
    C = o['act']['C_bytes']; pred = C * o['TB_replayed'] / days
    rows.append(dict(fs=lab, birth_days=days, TB_written_day=o['TB_replayed'] / days, C_replay=C, pred_TB_day=pred,
                     t1a=per.loc[fs, 't1a'], t1b=per.loc[fs, 't1b'], zw=per.loc[fs, 'zw'], ratio_t1a=per.loc[fs, 't1a'] / pred))
R = pd.DataFrame(rows); s = R[['TB_written_day', 'pred_TB_day', 't1a', 't1b', 'zw']].sum()
print(R.round(3).to_string(index=False))
print('pooled A-I: predicted %.3f TB/day, t1a %.3f, t1b %.3f, zw %.3f, t1a / predicted %.4f' % (s.pred_TB_day, s.t1a, s.t1b, s.zw, s.t1a / s.pred_TB_day))
s7 = R[R.fs.isin(list('ADEFGHI'))][['pred_TB_day', 't1a']].sum()
print('pooled A, D-I: predicted %.3f, t1a %.3f, ratio %.4f' % (s7.pred_TB_day, s7.t1a, s7.t1a / s7.pred_TB_day))
R.to_csv(sys.argv[2], index=False)
