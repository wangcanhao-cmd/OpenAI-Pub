from pathlib import Path
exec(Path('experiment.py').read_text().split('z=build()\nids=')[0])
from sklearn.linear_model import HuberRegressor
from sklearn.preprocessing import PolynomialFeatures
z=build()
ids=[k for k in z if k.startswith('id_')]
s=ids+['r1','r2','r3','r4','age','hasage','avg','recent','quiet','coverage1','coverage2','maxdrop','q95','big180','fall180','sd','drift','levelchange','peer_1_mean','peer_2_mean','peer_1_count','peer_2_count','todsin','todcos']
f=lambda pars,cs:[k+i for k in pars for i in cs]
z=z[z.y.notna()&z.r1.notna()&z.r2.notna()&z[f(WPAR,['l1'])].notna().all(axis=1)].copy()
sets={'DO_T':f(['DO','Temp'],['l1','d60','d15']), 'all_levels':f(WPAR,['l1']), 'all_deltas':f(WPAR,['d15','d60']), 'sal_chl_turb':f(['Sal','Chl','Turb'],['l1','d60'])}
def pred(tr,te):
 m=HistGradientBoostingRegressor(loss='poisson',max_iter=60,max_leaf_nodes=7,min_samples_leaf=25,l2_regularization=3,early_stopping=False).fit(tr[s],tr.y)
 return m.predict(te[s])
previous=[];ranks=[];result=[]
for day in [3,4,5,6,7]:
 tr=z[z.day<day].copy();te=z[z.day==day].copy()
 if day==3:
  # Initial residuals are built from chronological 6-hour internal blocks.
  for h in [6,12,18]:
   a=te[te.UTC.dt.hour<h];b=te[te.UTC.dt.hour.between(h,h+5)]
   if len(a)>=75 and len(b):
    b=b.copy();b['pred']=pred(a,b);b['resid']=b.y-b.pred;previous.append(b)
  continue
 p=pred(tr,te);v=pd.concat(previous);target=v.resid
 opts={}
 for k,qs in sets.items():
  m=make_pipeline(SimpleImputer(strategy='median'),StandardScaler(),Ridge(alpha=120)).fit(v[qs],target)
  delta=np.clip(m.predict(te[qs]),-1,1)
  for mix in [.25,.5,1.]:
   opts[(k,mix)]=np.maximum(0,p+mix*delta)
 if ranks:
  rank=pd.DataFrame(ranks).groupby(['recipe','mix']).agg(n=('n','sum'),ae=('ae','sum'))
  recipe,mix=(rank.ae/rank.n).idxmin()
  o=te[['UTC','day','channel','y']].copy();o['signal_resid']=p;o['water_resid']=opts[(recipe,mix)];o['recipe']=recipe;o['mix']=mix;result.append(o)
  print(day,len(o),recipe,mix,abs(o.y-o.signal_resid).mean(),abs(o.y-o.water_resid).mean(),flush=True)
 for (k,mix),y in opts.items():ranks.append(dict(recipe=k,mix=mix,n=len(te),ae=abs(te.y-y).sum()))
 te['pred']=p;te['resid']=te.y-p;previous.append(te)
p=pd.concat(result);p.to_csv('residual_predictions.csv',index=False)
for k in ['signal_resid','water_resid']:print(k,len(p),abs(p.y-p[k]).mean(),np.sqrt(np.mean((p.y-p[k])**2)))
