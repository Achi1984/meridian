"""Post-hoc attribution, no deployable sizing rule. Match total notional per block."""
import pandas as pd
a=pd.read_csv('ledger.csv')
a['week']=pd.to_datetime(a.day).dt.to_period('W-SUN').dt.start_time
a['block']=a.day.lt('2024').map({True:'early',False:'late'})
rows=[]
for k,b in [('full',a),*a.groupby('block')]:
    d=b[b.rule=='depth'].set_index(['coin','day']).sort_index()
    h=b[b.rule=='hold'].set_index(['coin','day']).sort_index()
    assert h.index.equals(d.index)
    common=h[d.alt>0]
    for name,r in [('all',h),('measured',common),('dynamic',d)]:
        scale=d.alt.sum()/r.alt.sum()
        w=(r.net-r.cost).groupby(r.week).sum()*scale
        rows.append(dict(block=k,rule=name,n=(r.alt>0).sum(),scale=scale,nominal=r.alt.sum()*scale,
                      net=r.net.sum()*scale,stress=w.sum()-w.nlargest(5).sum(),worst=r.net.min()*scale))
pd.DataFrame(rows).to_csv('exposure.csv',index=False,float_format='%.6f')
