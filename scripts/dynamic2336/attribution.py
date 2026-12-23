"""Descriptive attribution, no new thresholds or strategies."""
import pandas as pd
a=pd.read_csv('ledger.csv')
a['block']=a.day.lt('2024').map({True:'early',False:'late'})
a['budget']=a.alt+a.eth
base=a[a.rule=='hold'][['coin','day','net']].rename(columns={'net':'ref'})
a=a.merge(base,on=['coin','day'],validate='many_to_one')
a['difference']=a.net-a.ref
a['lost']=(a.net<0)&(a.ref>0)
a['better']=a.difference>1e-7
a['saved']=a.difference.clip(lower=0)
a['sacrificed']=(-a.difference).clip(lower=0)
a['early_exit']=(a.t<7200)&(a.alt>0)
a['active']=a.alt>0
a['cash']=a.alt==0
a['winner']=a.net>0
a['traded_ref']=a.ref*a.active
fields=['active','cash','early_exit','lost','better','winner','saved','sacrificed','traded_ref','net','difference','budget']
rows=[]
for k in ['block','phase','why']:
    z=a.groupby(['rule',k])[fields].sum().reset_index().rename(columns={k:'label'})
    z.insert(0,'key',k)
    rows.append(z)
pd.concat(rows).to_csv('attribution.csv',index=False,float_format='%.6f')
print(a.groupby('rule')[fields].sum().round(2).to_string())
