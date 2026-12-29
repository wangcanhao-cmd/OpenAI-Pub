import pandas as pd,numpy as np
from pathlib import Path
root=Path('core')
d=pd.read_csv(root/'predictions.csv')
for key in ['hurdle','residual']:
 q=pd.read_csv(key+'_predictions.csv')
 p=[c for c in q if c.startswith(('hurdle_','signal_resid','water_resid'))]
 d=d.merge(q[['UTC','channel']+p],on=['UTC','channel'],validate='one_to_one')
cols=['signal','water_same','water_optimized','signal_same_as_water_optimized','hurdle_signal','hurdle_water','signal_resid','water_resid']
pairs=[('signal','water_same'),('signal_same_as_water_optimized','water_optimized'),('hurdle_signal','hurdle_water'),('signal_resid','water_resid')]
rng=np.random.default_rng(119)
def m(q,k):
 e=q[k]-q.y; return pd.Series(dict(n=len(q),times=q.UTC.nunique(),MAE=abs(e).mean(),RMSE=np.sqrt(np.mean(e**2)),bias=np.mean(e)))
u=[];b=[];v=[]
d.UTC=pd.to_datetime(d.UTC,utc=True);d['block']=d.UTC.dt.floor('3h')
for name,q in [('all',d),('Dec5_6',d[d.day.isin([5,6])]),('nonzero',d[d.y>0]),('dense',d[d.y>=4]),('4_previous',d.dropna(subset=['r3','r4']))]:
 for k in cols:u.append(dict(cohort=name,method=k,**m(q,k)))
 for s,w in pairs:
  g=q.assign(ae=abs(q[w]-q.y)-abs(q[s]-q.y),ss=(q[s]-q.y)**2,sw=(q[w]-q.y)**2).groupby('block').agg(n=('ae','size'),ae=('ae','sum'),ss=('ss','sum'),sw=('sw','sum'))
  t=rng.integers(0,len(g),size=(4000,len(g))); n,e,ss,sw=g.to_numpy()[t].sum(axis=1).T
  sums=g.sum()
  b.append(dict(cohort=name,comparison=w,n=len(q),blocks=len(g),delta_MAE=sums.ae/sums.n,MAE_p025=np.quantile(e/n,.025),MAE_p975=np.quantile(e/n,.975),delta_RMSE=np.sqrt(sums.sw/sums.n)-np.sqrt(sums.ss/sums.n),RMSE_p025=np.quantile(np.sqrt(sw/n)-np.sqrt(ss/n),.025),RMSE_p975=np.quantile(np.sqrt(sw/n)-np.sqrt(ss/n),.975)))
for date,q in d.groupby('day'):
 for k in cols:v.append(dict(day=date,method=k,**m(q,k)))
for file,l in [('summary',u),('paired_stability',b),('by_day',v)]:
 p=pd.DataFrame(l);p.to_csv(file+'.csv',index=False)
 print(file,p.query("cohort=='all'").to_string(index=False) if 'cohort' in p else p.to_string(index=False))
