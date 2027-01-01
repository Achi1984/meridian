"""Subset of BTC200. Run expand.py there first."""
import pandas as pd

def run():
    x=pd.read_csv('../btc191-200/events.csv')
    y=pd.read_csv('../btc191-200/panel.csv')
    cols=['symbol','start','cost']
    d=x.merge(y,on=cols,validate='one_to_one',suffixes=('','_frozen'))
    if len(d)!=len(y) or len(y)!=924 or not (d.maker==d.maker_frozen).all():
        raise ValueError('calendar')
    d[d.symbol.isin(['XRP','DOT'])][cols+['opening','limit','taker','maker']].to_csv('prices.csv',index=False,float_format='%.12g')

if __name__=='__main__':
    run()
