"""Descriptive checks and locked selection. No execution interface."""
import pandas as pd
from loss90 import ROOT,trades
from risk90 import save

def select(risk):
    if set(risk.name)!={'Mix','Binance','OKX'} or len(risk)!=6:
        raise ValueError('incomplete')
    rows=[]
    for name,g in risk.groupby('name'):
        if sorted(g.bp)!=[10,20] or not g.dd.between(0,100).all(): raise ValueError('costs or dd')
        by=g.set_index('bp')
        stress=by.at[20,'ex5weeks']
        rows.append(dict(name=name,stress=stress,dd_max=g.dd.max(),holm=by.at[10,'holm129'],
                         eligible_research=stress>0 and g.dd.max()<=10,
                         filters_complete=False,fills_complete=False))
    result=pd.DataFrame(rows).sort_values('stress',ascending=False)
    result['priority']=result.eligible_research & (result.eligible_research.cumsum()==1)
    result['approved']=result.priority & result.filters_complete & result.fills_complete & (result.holm<.05)
    return result

def main():
    save(select(pd.read_csv('risk.csv')),'decision')
    f=trades().query("period=='2026' and venue=='Binance'").copy()
    f['weight_effect']=f.net-f.matched
    save(f[['coin','net','matched','weight_effect']].sort_values('weight_effect'),'attribution')
    a=pd.read_csv('legs.tmp').query("venue=='Binance' and kind=='entry'")
    b=pd.read_csv(ROOT/'events2329.csv').query("age==7 and phase=='flat'")
    z=a.merge(b[['coin','day','depth']],on=['coin','day'],how='left',validate='one_to_one')
    z['pct_of_prior_band']=100*z.units*z.price/z.depth.where(z.depth>0)
    save(z[['coin','day','depth','pct_of_prior_band']],'prior_band')

if __name__=='__main__': main()
