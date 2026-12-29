import numpy as np,pandas as pd
a=pd.read_csv('core/all_models_diagnostic.csv')
pairs=[]
for d in [5,6,7]:
 v=a[(a.day<d)&a.water.eq('none')].copy()
 v['ae']=v.n*v.MAE
 s=v.groupby(['signal','model']).agg(n=('n','sum'),ae=('ae','sum')); sm,m=(s.ae/s.n).idxmin()
 q=a[(a.day==d)&(a.signal==sm)&(a.model==m)&a.water.isin(['none','DO_T_now_sensitivity','DO_T_15m'])].copy(); pairs.append(q)
p=pd.concat(pairs);p.to_csv('same_timestamp_sensitivity.csv',index=False)
for name,g in p.groupby('water'):
 print(name,g.n.sum(),np.average(g.MAE,weights=g.n),np.sqrt(np.average(g.RMSE**2,weights=g.n)))
