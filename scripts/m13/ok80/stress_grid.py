"""Descriptive execution audit only. Not a new entry signal."""
from sim80 import fills
import pandas as pd
def run():
    a,b=fills(True)
    rows=[]
    for (bp,mode),g in a.groupby(['bp','mode']):
        if mode not in ('bundle','instant'): continue
        matched=pd.read_csv('trades.tmp')
        subset=matched[(matched.venue=='Binance')&(matched.bp==bp)&(matched['mode']==mode)&matched.coin.isin(g.coin)]
        if len(subset)!=len(g): raise ValueError('cohort')
        h=b[(b.bp==bp)&(b['mode']==mode)]
        rows.append(dict(mode=mode,bp=bp,n=len(g),unrounded=subset.net.sum(),rounded=g.net.sum(),
            entry_cut=g.entry_cut.sum(),offgrid=h.offgrid.sum(),small=h.small.sum(),legs=len(h)))
    pd.DataFrame(rows).to_csv('bin_grid_stress.csv',index=False)
if __name__=='__main__':run()
