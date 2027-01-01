"""Concentration diagnostic only, never choose a cutoff on these dates."""
import pandas as pd

def run():
    x=pd.read_csv('../btc191-200/panel.csv')
    y=pd.read_csv('../qt481-500/partials.csv')
    z=x[(x.symbol=='ALGO')&(x.vol>=5)].merge(y,on=['start','cost'],validate='one_to_one')
    rows=[]
    for (year,cost),g in z.groupby([z.start.str[:4],z.cost]):
        a=g.groupby(g.start.str[:10]).partial.sum()
        rows.append(dict(year=year,cost=cost,days=len(a),best=a.idxmax(),best_net=a.max(),
              remainder=a.sum()-a.max(),all_partial=a.sum(),direct=g.direct.sum(),full=g.full.sum()))
    pd.DataFrame(rows).to_csv('days.csv',index=False,float_format='%.10g')

if __name__=='__main__':
    run()
