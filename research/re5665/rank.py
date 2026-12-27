"""RE64–65. Time windows and risk budgets stay separate."""
import pandas as pd
import numpy as np


def peer(model):
    if model.startswith('RE63'): return 'rotation','RE63_mix_hold'
    if model.startswith('RE62'): return 'daily',model.rsplit('_',1)[0]+'_hold'
    if model.startswith(('earn','stocks')):return 'daily','SPY_hold'
    asset=model[:3]
    if model.endswith(('_open','_gap')):return asset+'_intraday',None
    if model.endswith('_vol'):return 'risk',asset+'_hold_vol'
    return 'daily',asset+'_hold'


def run():
    full=pd.concat([pd.read_csv(x+'.csv') for x in ['indices','stocks','earn_scores','rot_summary']],ignore_index=True)
    full.to_csv('results.csv',index=False)
    s=full[full.cost.isin(['stress','base'])]
    rows=[]
    for model,g in s.groupby('model'):
        assert len(g)==4 and not g.duplicated(['era','cost']).any()
        group,control=peer(model)
        delta=np.nan
        if control is not None:
            cols=['cost','era']
            delta=(g.set_index(cols).net-s[s.model==control].set_index(cols).net).min()
        stress=g[g.cost=='stress']
        reasons=[]
        if model==control: reasons.append('benchmark')
        if control is None: reasons.append('partial_history')
        if g.n.min()<30: reasons.append('sample')
        if g.net.min()<=0: reasons.append('net')
        if g.no5.min()<=0: reasons.append('trades')
        if g.no5weeks.min()<=0: reasons.append('weeks')
        if delta<=0: reasons.append('vs_hold')
        if model=='stocks_top5': reasons.append('corporate_actions')
        reasons.append('fills_unverified')
        rows.append((group,model,stress.net.min()/10,stress.dd_pct.max(),g.n.min(),g.no5.min(),g.no5weeks.min(),control,delta,'|'.join(reasons)))
    a=pd.DataFrame(rows,columns='group model worst_stress_pct stress_dd_pct min_n min_no5 min_no5weeks hold min_excess_usd blockers'.split())
    a=a.sort_values(['group','worst_stress_pct','stress_dd_pct'],ascending=[True,False,True])
    a.insert(1,'rank',a.groupby('group').cumcount()+1)
    a.to_csv('ranking.csv',index=False,float_format='%.4f')
    costs=[]
    for size in (166.67,200,1000):
        for label,per_side in [('US_base',.0003*size+.35),('US_stress',.0006*size+.70),
                              ('US_stock',.0005*size+.35),('EUR_floor',.0001*size),
                              ('FX_conversion',.0018*size),('EU_tiered',max(1.25,.0005*size)+.0003*size)]:
            costs.append([label,size,2*per_side,20000*per_side/size])
    pd.DataFrame(costs,columns='scenario nominal roundtrip bp'.split()).to_csv('costs.csv',index=False,float_format='%.4f')

if __name__=='__main__':run()
