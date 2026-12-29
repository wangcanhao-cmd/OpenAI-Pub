from pathlib import Path
exec(Path('experiment.py').read_text().split('z=build()\nids=')[0])
from sklearn.ensemble import HistGradientBoostingClassifier
z=build()
ids=[k for k in z if k.startswith('id_')]
s=ids+'r1 r2 r3 r4 coverage1 coverage2 coverage3 coverage4 age hasage avg med quiet trend recent level levelchange sd maxdrop maxrise mad drift q95 sdavg madavg q95avg abs60 abs180 abs900 big180 big450 rise180 fall180 peak'.split()
peer=[k for k in z if k.startswith('peer_')];time=['todsin','todcos']
f=lambda pars,cs:[k+i for k in pars for i in cs]
z=z[z.y.notna()&z.r1.notna()&z.r2.notna()&z[f(WPAR,['l1'])].notna().all(axis=1)].copy()
def learner(kind,tr,te,x):
 if kind=='classifier':
  k=HistGradientBoostingClassifier(max_iter=45,max_leaf_nodes=5,min_samples_leaf=24,l2_regularization=3,early_stopping=False)
  return k.fit(tr[x],tr.y>0).predict_proba(te[x])[:,1]
 k=HistGradientBoostingRegressor(loss=kind,max_iter=55,max_leaf_nodes=5,min_samples_leaf=24,l2_regularization=3,early_stopping=False)
 return k.fit(tr[x],tr.y).predict(te[x])
def components(tr,te,x):
 return learner('classifier',tr,te,x),learner('poisson',tr[tr.y>0],te,x),np.maximum(0,learner('absolute_error',tr[tr.y>0],te,x))
recipes={'signal':[],'do_temp':f(['DO','Temp'],['l1','d60']),'all_changes':f(WPAR,['d15','d60']),'sal_chl_turb':f(['Sal','Chl','Turb'],['l1','d60'])}
def predict(k,tr,te):
 prob,mean,med=components(tr,te,s+peer+time+recipes[k])
 # train candidate weights on prior folds only, same algorithm for both feature sets
 return {a:(1-a)*prob*mean+a*np.where(prob>.5,med,0) for a in [0,.25,.5,.75,1.]}
rank=[];outs=[]; scores=[]
for d in [4,5,6,7]:
 tr=z[z.day<d];te=z[z.day==d].copy(); assert tr.ms.max()+S<=te.ms.min()
 if not len(te):continue
 cache={k:predict(k,tr,te) for k in recipes}
 if rank:
  rr=pd.DataFrame(rank)
  rr=rr.groupby(['case','a']).agg(n=('n','sum'),ae=('ae','sum')).assign(mae=lambda h:h.ae/h.n).reset_index().sort_values('mae')
  picks=[rr[rr.case.eq('signal')].iloc[0],rr[~rr.case.eq('signal')].iloc[0]]
  o=te[['UTC','day','channel','y']].copy()
  for row,label in zip(picks,['hurdle_signal','hurdle_water']):
   pp=cache[row.case][row.a];o[label]=pp
   scores.append(dict(day=d,n=len(o),label=label,case=row.case,mix=row.a,mae=abs(o.y-pp).mean(),rmse=np.sqrt(np.mean((o.y-pp)**2))))
  outs.append(o)
 for k,m in cache.items():
  for a,y in m.items():rank.append(dict(case=k,a=a,n=len(te),ae=abs(te.y-y).sum()))
p=pd.concat(outs)
p.to_csv('hurdle_predictions.csv',index=False)
l=pd.DataFrame(scores);l.to_csv('hurdle_scores.csv',index=False);print(l.to_string(index=False))
for k in ['hurdle_signal','hurdle_water']:print(k,len(p),abs(p.y-p[k]).mean(),np.sqrt(np.mean((p.y-p[k])**2)))
