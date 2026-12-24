import sys, os, json, numpy as np, pandas as pd
sys.path.insert(0,'experiments/e10_multi_fs'); sys.path.insert(0,'experiments/e13_lifecycle_classes')
import pipeline as P, classes as C13
fs, d, e10f = sys.argv[1], sys.argv[2], sys.argv[3]
e10=json.load(open(e10f))
A,_,_,_=C13.load(d); rc=A['ev']==4
L=P.lifecycles({k:A.pop(k)[~rc] for k in ('t','key','ev','size','nlink','prefix')}); del A
E=(L.status!='censored').to_numpy().astype(float); b=L.bytes.to_numpy().astype(float)
kh=P.KM(L.T_hi.to_numpy(),E)
out={'fs':fs,'lifecycles':[int(len(L)),e10['lifecycles']],'status':[L.status.value_counts().to_dict(),e10['status']],'TB':[b.sum()/1e12,e10['TB_written']]}
for wn,w in (('bytes',b),('count',np.ones(len(L)))):
    m=P.metrics(kh.S(w),e10['peff_h'])
    out[wn]={k:[round(m[k],4),round(e10[wn][k],4)] for k in ('V6_h','C6','Vratio_1h','Cinc_1h_pct','waste_28d','S_28d','S_1d','S_30m')}
print(json.dumps(out,default=float))
