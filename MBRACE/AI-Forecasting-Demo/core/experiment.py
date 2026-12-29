import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'): os.environ[k]='1'
import numpy as np,pandas as pd
from pathlib import Path
from itertools import product
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from sklearn.ensemble import ExtraTreesRegressor, HistGradientBoostingRegressor, RandomForestRegressor
P=Path('../source')
S=900000
D=pd.read_csv(P/'December_bins.csv')
W=pd.read_csv(P/'December_water.csv').query('fault==0').set_index('ms')
E=pd.read_csv(P/'December_events.csv')
WPAR=['DO','Temp','Sal','Turb','pH','Chl','Cond']
G=D.pivot(index='ms',columns='channel',values='rate')
def build():
 out=[]
 for c,d in D.groupby('channel'):
  x=d.set_index('ms').sort_index()
  idx=np.arange(x.index.min(),x.index.max()+S,S)
  x=x.reindex(idx)
  y=pd.DataFrame({'ms':idx,'channel':c,'y':x.rate,'obs':x.n,'seconds':x.seconds},index=idx)
  for i in range(1,5):
   y['r'+str(i)]=x.rate.shift(i)
   y['coverage'+str(i)]=x.seconds.shift(i)/900
  for k in ['level','sd','maxdrop','maxrise','mad','drift','q95','abs60','abs180','abs900','big180','big450','rise180','fall180','peak']:
   y[k]=x[k].shift()
  for k in ['sd','mad','level','q95']:
   y[k+'avg']=x[k].shift().rolling(4,min_periods=2).mean()
  r=y[['r1','r2','r3','r4']]
  y['avg']=r.mean(axis=1);y['med']=r.median(axis=1);y['quiet']=(r==0).sum(axis=1)
  y['trend']=y.r1-y.r2;y['levelchange']=y.level-y.levelavg
  y['recent']=(r*np.array([4,2,1,1])).sum(axis=1)/(r.notna()*np.array([4,2,1,1])).sum(axis=1)
  # Unknown event age is kept missing rather than treated as a long quiet period.
  e=np.sort(E.loc[E.channel.eq(c),'t'].to_numpy(dtype=np.int64))
  j=np.searchsorted(e,idx,side='left')-1
  cont=(y.r1.notna().astype(int)+(y.r1.notna()&y.r2.notna()).astype(int)+(y.r1.notna()&y.r2.notna()&y.r3.notna()).astype(int)+(r.notna().all(axis=1)).astype(int)).to_numpy()
  age=idx-e[np.clip(j,0,len(e)-1)]
  y['age']=np.where((j>=0)&(age>0)&(age<=cont*S),np.log1p(np.maximum(age,0)/1000),np.nan)
  y['hasage']=y.age.notna().astype(int)
  for i in (1,2):
   neighbors=G.drop(columns=c).reindex(idx-i*S)
   for key, f in [('mean',neighbors.mean(axis=1)),('max',neighbors.max(axis=1)),('count',neighbors.count(axis=1))]:
    y[f'peer_{i}_{key}']=f.to_numpy()
  y['todsin']=np.sin(2*np.pi*((idx-6*3600000)%86400000)/86400000)
  y['todcos']=np.cos(2*np.pi*((idx-6*3600000)%86400000)/86400000)
  for k in WPAR:
   z=[W[k].reindex(idx-i*S).to_numpy() for i in range(9)]
   for i in [0,1,2,4,8]: y[f'{k}l{i}']=z[i]
   y[k+'d15']=z[1]-z[2];y[k+'d60']=z[1]-z[5]
   y[k+'mean']=np.mean(z[1:5],axis=0);y[k+'range']=np.ptp(z[1:5],axis=0)
  out.append(y)
 z=pd.concat(out,ignore_index=True).sort_values(['ms','channel']).reset_index(drop=True)
 z['UTC']=pd.to_datetime(z.ms,unit='ms',utc=True);z['day']=z.UTC.dt.day
 z=pd.concat([z,pd.get_dummies(z.channel,prefix='id',dtype=float)],axis=1)
 return z[z.UTC.between(pd.Timestamp('2026-12-02T00Z'),pd.Timestamp('2026-12-08T00Z'),inclusive='left')].copy()
z=build()
ids=[k for k in z if k.startswith('id_')]
base=ids+'r1 r2 r3 r4 coverage1 coverage2 coverage3 coverage4 age hasage avg med quiet trend recent level levelchange sd maxdrop maxrise mad drift q95 sdavg madavg q95avg abs60 abs180 abs900 big180 big450 rise180 fall180 peak'.split()
peer=[k for k in z if k.startswith('peer_')];time=['todsin','todcos']
signal={'individual':base,'peers':base+peer,'clock':base+time,'peers_clock':base+peer+time}
def f(pars, suffixes):return [k+s for k in pars for s in suffixes]
wet={'DO_T_15m':f(['DO','Temp'],['l1']), 'DO_T_history':f(['DO','Temp'],['l1','l2','l4','d15','d60','mean','range']), 'all_levels':f(WPAR,['l1']), 'all_changes':f(WPAR,['d15','d60']), 'all_history':f(WPAR,['l1','l2','l4','l8','d15','d60','mean','range']), 'salinity_conductivity':f(['Sal','Cond'],['l1','d60']), 'turbidity_chl':f(['Turb','Chl'],['l1','d60']), 'DO_only':f(['DO'],['l1','d60']), 'temperature_only':f(['Temp'],['l1','d60']), 'DO_T_now_sensitivity':f(['DO','Temp'],['l0','l1'])}
def make(k):
 vals={
 'ridge':lambda:Ridge(alpha=40),
 'extra_med':lambda:ExtraTreesRegressor(n_estimators=120,min_samples_leaf=12,max_features=.8,random_state=91,n_jobs=1),
 'rf_shallow':lambda:RandomForestRegressor(n_estimators=95,max_depth=5,min_samples_leaf=15,max_features=.8,random_state=91,n_jobs=1),
 'poisson':lambda:HistGradientBoostingRegressor(loss='poisson',max_iter=65,learning_rate=.06,max_leaf_nodes=7,min_samples_leaf=22,l2_regularization=2,early_stopping=False,random_state=91),
 'absolute':lambda:HistGradientBoostingRegressor(loss='absolute_error',max_iter=65,learning_rate=.06,max_leaf_nodes=7,min_samples_leaf=22,l2_regularization=2,early_stopping=False,random_state=91)
 }
 return make_pipeline(SimpleImputer(strategy='median',add_indicator=True),StandardScaler(),vals[k]()) if k=='ridge' else make_pipeline(SimpleImputer(strategy='median',add_indicator=True),vals[k]())
def fit(tr,te,cols,m):
 q=make(m).fit(tr[cols],tr.y)
 if m=='extra_med':
  p=np.median([tr_.predict(q[0].transform(te[cols])) for tr_ in q[-1].estimators_],axis=0)
 else:p=q.predict(te[cols])
 return np.maximum(0,p)
def metrics(y,p):
 e=p-y
 return {'MAE':abs(e).mean(),'RMSE':np.sqrt(np.mean(e**2)),'bias':np.mean(e)}
# Shared cohort: valid target, at least 2 consecutive previous bins, and
# all 7 water values from a reading at least 15 minutes old.
ok=z.y.notna()&z.r1.notna()&z.r2.notna()&z[f(WPAR,['l1'])].notna().all(axis=1)
print('Counts',pd.DataFrame({'valid':z.y.notna().groupby(z.day).sum(),'common':ok.groupby(z.day).sum()}).to_string(),flush=True)
z=z[ok].copy(); testdays=[d for d in [5,6,7] if (z.day==d).sum()];print('Range',z.UTC.min(),z.UTC.max(),'test',testdays,flush=True)
models=['ridge','poisson','absolute']
cfg=[(sm,'none',m) for sm,m in product(signal,models)]+[(sm,w,m) for sm,w,m in product(signal,wet,models)]
pred={}; records=[]
for d in [4]+testdays:
 tr=z[z.day<d];te=z[z.day==d];assert tr.ms.max()+S<=te.ms.min()
 for sm,w,m in cfg:
  p=fit(tr,te,signal[sm]+wet.get(w,[]),m)
  pred[(d,sm,w,m)]=p
  records.append({'day':d,'n':len(te),'signal':sm,'water':w,'model':m,**metrics(te.y.to_numpy(),p)})
 print('finished day',d,flush=True)
a=pd.DataFrame(records);a.to_csv('all_models_diagnostic.csv',index=False)
base_out=[];picked=[]
for d in testdays:
 inner=a[a.day<d].copy()
 inner['wmae']=inner.n*inner.MAE;inner['wsq']=inner.n*inner.RMSE**2
 rank=inner.groupby(['signal','water','model']).agg(n=('n','sum'),wa=('wmae','sum'),ws=('wsq','sum')).reset_index()
 rank['MAE']=rank.wa/rank.n;rank['RMSE']=np.sqrt(rank.ws/rank.n)
 rank=rank.sort_values(['MAE','RMSE'],kind='stable')
 dry=rank.query("water=='none'").iloc[0]
 # Estimate the incremental value of water with the SAME selected architecture/model.
 same=rank[(rank.signal==dry.signal)&(rank.model==dry.model)&(~rank.water.isin(['none','DO_T_now_sensitivity']))]
 # The predeclared wet search has matched recipes for all signal layouts below.
 if same.empty:raise ValueError(dry.to_dict())
 add=same.iloc[0]
 # Also allow selecting a separately optimized wet pipeline.
 other=rank[~rank.water.isin(['none','DO_T_now_sensitivity'])].iloc[0]
 dry_for_other=rank[(rank.signal==other.signal)&(rank.model==other.model)&(rank.water=='none')].iloc[0]
 te=z[z.day==d]
 outd=te[['UTC','day','channel','y','obs','seconds','r3','r4']].copy()
 for label,row in [('signal',dry),('water_same',add),('water_optimized',other),('signal_same_as_water_optimized',dry_for_other)]:
  s,w,m=row[['signal','water','model']]
  outd[label]=pred[d,s,w,m]
  picked.append(dict(day=d,n=len(te),version=label,signal=s,water=w,model=m,inner_MAE=row.MAE,**metrics(te.y.to_numpy(),outd[label].to_numpy())))
 base_out.append(outd)
p=pd.concat(base_out);p.to_csv('predictions.csv',index=False)
q=pd.DataFrame(picked);q.to_csv('selected_by_day.csv',index=False);print(q.to_string(index=False),flush=True)
legacy=pd.read_csv(P/'rolling_predictions.csv')
legacy.UTC=pd.to_datetime(legacy.UTC,utc=True);p=p.merge(legacy[['UTC','channel','ensemble_signal','ensemble_water','median_forest_signal']],on=['UTC','channel'],how='left')
summary=[]
for sub,data in [('all',p),('matched_legacy',p.dropna(subset=['ensemble_signal'])),('nonzero',p[p.y>0]),('dense',p[p.y>=4])]:
 for label in ['signal','water_same','water_optimized','signal_same_as_water_optimized','ensemble_signal','ensemble_water','median_forest_signal']:
  t=data.dropna(subset=[label])
  if len(t):summary.append(dict(cohort=sub,method=label,n=len(t),times=t.UTC.nunique(),**metrics(t.y.to_numpy(),t[label].to_numpy())))
out=pd.DataFrame(summary);out.to_csv('summary.csv',index=False);print(out.to_string(index=False),flush=True)
