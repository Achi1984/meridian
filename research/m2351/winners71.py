"""M23.71–80. Retrospective labels only. No weights or entry signals."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

DAY=86400000
FIELDS=['entry','net4','ret4','vol4','base','fix48','fix72','dynamic']
MARKETS=('early','OKX','reprice','Binance')


def describe(rows):
    if len(rows)<=5 or rows.duplicated(['entry','symbol']).any():
        raise ValueError('incomplete or duplicate opportunities')
    if not np.isfinite(rows[FIELDS].to_numpy(dtype=float)).all() or (rows.vol4<0).any():
        raise ValueError('invalid observation')
    ranked=rows.sort_values(['base','entry','symbol'],ascending=[False,True,True])
    for label,g in (('top5',ranked.iloc[:5]),('rest',ranked.iloc[5:])):
        result=dict(group=label,n=len(g),positive4=int((g.net4>0).sum()),
                    median_net4=g.net4.median(),median_ret4_pct=g.ret4.median(),
                    median_vol4=g.vol4.median(),base=g.base.sum())
        for model in ('fix48','fix72','dynamic'):
            delta=g[model]-g.base
            result[model]=g[model].sum()
            result[model+'_delta']=delta.sum()
            result[model+'_better']=int((delta>1e-8).sum())
        result['top_entries_utc']=' '.join(
            f"{r.symbol}@{pd.Timestamp(r.entry,unit='ms'):%Y-%m-%d}" for r in g.itertuples()
        ) if label=='top5' else ''
        yield result


def run(out):
    df=pd.read_csv(out/'events.csv',float_precision='round_trip')
    if set(df.market)!=set(MARKETS) or set(df.bp)!={7,14}:
        raise ValueError('unexpected cases')
    table=[]
    for market in MARKETS:
        start,stop=(1643414400000,1704067200000) if market=='early' else (1706486400000,1796083200000)
        panel=df[df.market==market]
        if not ((panel.entry>=start)&(panel.entry+3*DAY<stop)).all():
            raise ValueError('incomplete window')
        keys=['entry','symbol']
        def ids(bp):
            return set(panel[panel.bp==bp][keys].itertuples(index=False,name=None))
        if ids(7)!=ids(14):
            raise ValueError('cost cases differ')
        for bp in (7,14):
            for row in describe(panel[panel.bp==bp]):
                table.append(dict(market=market,bp=bp,**row))
    pd.DataFrame(table).to_csv(out/'winners.csv',index=False,float_format='%.8f')


if __name__=='__main__':
    run(Path(sys.argv[1]))
