from pathlib import Path
import os
code=Path('core/experiment.py').read_text().replace("P=Path('../source')","P=Path('source')")
exec(code.split('# Shared cohort:')[0])
z=z[z.y.notna()&z.r1.notna()&z.r2.notna()&z[f(WPAR,['l1'])].notna().all(axis=1)].copy()
c=pd.read_csv('core/selected_by_day.csv').query("version=='signal'")
rows=[]
for o in c.itertuples():
 tr=z[z.day<o.day];te=z[z.day==o.day]
 q=te[['UTC','channel','y','day','r3','r4']].copy()
 for k in ['none','DO_T_15m','DO_T_now_sensitivity']:
  q[k]=fit(tr,te,signal[o.signal]+wet.get(k,[]),o.model)
 rows.append(q)
x=pd.concat(rows); x.to_csv('fixed_water_predictions.csv',index=False)
old=pd.read_csv('core/predictions.csv')
np.testing.assert_allclose(x.none,old.signal,atol=1e-12)
groups=[]
for key,data in [('all',x),('four_priors',x.dropna(subset=['r3','r4'])),*list(x.groupby('day'))]:
 for k in ['none','DO_T_15m','DO_T_now_sensitivity']:
  groups.append(dict(cohort=key,n=len(data),method=k,**metrics(data.y.to_numpy(),data[k].to_numpy())))
gp=pd.DataFrame(groups);gp.to_csv('fixed_water_scores.csv',index=False);print(gp.to_string(index=False))
x['block']=x.UTC.dt.floor('3h');x['diff']=abs(x.DO_T_15m-x.y)-abs(x.none-x.y)
x['ss']=(x.none-x.y)**2;x['sw']=(x.DO_T_15m-x.y)**2
b=x.groupby('block').agg(n=('diff','size'),ae=('diff','sum'),ss=('ss','sum'),sw=('sw','sum'))
i=np.random.default_rng(119).integers(0,len(b),size=(4000,len(b)))
n,a,s,w=b.to_numpy()[i].sum(axis=1).T
ci=np.quantile(a/n,[.025,.975]);ci2=np.quantile(np.sqrt(w/n)-np.sqrt(s/n),[.025,.975])
print('MAE bounds',ci,'RMSE bounds',ci2)
pd.DataFrame([dict(n=len(x),blocks=len(b),MAE_low=ci[0],MAE_high=ci[1],RMSE_low=ci2[0],RMSE_high=ci2[1])]).to_csv('fixed_water_stability.csv',index=False)
