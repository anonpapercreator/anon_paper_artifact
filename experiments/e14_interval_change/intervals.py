"""e14: migrate-policy run intervals, July 29 to December 21, 2026.

Inputs (copy from the private data repository: lifetime_study/policy_log/):
  old.txt = policy_log.txt
  new.txt = policy_log_20260930_20261221.txt
Same regular expressions as e09/plog.py. Times are UTC in the released logs.
Writes runs.pkl and prints weekly interval statistics over all migrate policies.
"""
import re, pandas as pd, numpy as np
p1=re.compile(r"(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d+ .*?[Pp]olicy '?([A-Za-z0-9]+)_migrate_policy'? submitted (\d+|no) records")
p2=re.compile(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d+ .*"policy_name":"([A-Za-z0-9]+)_migrate_policy".*No records submitted')
rows=[]
for fn in ['old.txt','new.txt']:
    for l in open(fn,errors='replace'):
        m=p1.search(l)
        if m: rows.append((m.group(1),m.group(2).upper(),0 if m.group(3)=='no' else int(m.group(3)),fn)); continue
        m=p2.search(l)
        if m: rows.append((m.group(1),m.group(2).upper(),0,fn))
d=pd.DataFrame(rows,columns=['t','fs','n','src']); d['t']=pd.to_datetime(d['t'])
d=d.drop_duplicates(['t','fs','n']).sort_values(['fs','t'])
d['gap']=d.groupby('fs').t.diff().dt.total_seconds()/3600
d.to_pickle('runs.pkl')
print(len(d), d.t.min(), d.t.max(), sorted(d.fs.unique()))
d['wk']=d.t.dt.to_period('W-SUN')
w=d.dropna(subset=['gap']).groupby('wk').gap.agg(['count','median',lambda x:x.quantile(.1),lambda x:x.quantile(.9)])
print(w.round(2).to_string())
