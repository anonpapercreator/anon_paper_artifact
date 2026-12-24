# Completed first month for A (A): first-month directories plus the July 29 to August 27 directories.
# Differs from ../load.py only in keeping rows timed in the window [2026-08-28, 2026-09-27) at read time,
# which every e08 script applies afterwards anyway; this bounds memory when the lookback files are added.
import pandas as pd, glob, numpy as np
T0=pd.Timestamp('2026-08-28').timestamp(); T1=pd.Timestamp('2026-09-27').timestamp()
cols="t ev key size nlink ext prefix node excl atime mtime".split()
fs=sorted(glob.glob('audit/A_2026*.tsv.gz'))
parts=[]
for f in fs:
    d=pd.read_csv(f,sep='\t',names=cols,header=None,dtype={'key':str,'prefix':str,'ext':str,'node':str},
                  na_values=['','-'],keep_default_na=False)
    parts.append(d[(d.t>=T0)&(d.t<T1)])
df=pd.concat(parts,ignore_index=True)
df['ev']=df.ev.astype('category')
df.to_parquet('audit.parquet')
print(len(fs),'files'); print(df.shape); print(df.dtypes); print(df.node.value_counts()); print(df.excl.value_counts())
