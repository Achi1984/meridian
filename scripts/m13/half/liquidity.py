"""Descriptive coverage and fee diagnostics. Never infer a fill from a rejection."""
from pathlib import Path
import io
import pandas as pd
import numpy as np
HERE=Path(__file__).resolve().parent


def coverage(frame):
    confirmed=(frame.status=='confirmed') & (frame.prior_quote>0) & np.isfinite(frame.prior_quote)
    enough=confirmed & (frame.amount<=frame.prior_quote*.001)
    return int(confirmed.sum()),int(enough.sum())


def audit():
    data=pd.read_csv(io.BytesIO(b''.join(p.read_bytes() for p in sorted(HERE.glob('ledger.part*')))))
    events=pd.read_csv(HERE.parent/'events2329.csv')
    venue=pd.concat([pd.read_csv(HERE/name) for name in ['global.csv','eu.csv']])
    venue=venue.sort_values('prior_quote',na_position='first').drop_duplicates(['coin','day'],keep='last')
    result=[]
    for bp,f in data[data['mode']=='half'].groupby('bp'):
        frame=f.merge(events[['coin','day','age','depth']],on=['coin','day','age'],how='left',validate='1:1')
        frame=frame.merge(venue,on=['coin','day'],how='left',validate='1:1')
        confirmed,enough=coverage(frame)
        depth=frame.depth.where(frame.depth>0)
        share=100*frame.amount/depth
        costs=f.fees.sum()
        result.append(dict(bp=bp,n=len(f),okx_confirmed=confirmed,okx_capacity=enough,
                fee_model=costs*5/bp,execution_model=costs*(bp-5)/bp,
                binance_depth_n=depth.count(),binance_median_pct=share.median(),
                binance_max_pct=share.max(),binance_max_coin=frame.loc[share.idxmax(),'coin']))
    pd.DataFrame(result).to_csv(HERE/'liquidity.csv',index=False,float_format='%.8f')


if __name__=='__main__':
    audit()
