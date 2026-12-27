"""Read saved public L2 responses from depth/{bv,ok}-{symbol}-{quote}.json."""
import json
from pathlib import Path
import pandas as pd

def fill(levels,quantity):
    cost=0
    for p,s,*_ in levels:
        take=min(quantity,float(s))
        cost+=take*float(p)
        quantity-=take
        if quantity<=1e-12: return cost
    return None

def assess(paths):
    rows=[]
    for f in paths:
        venue,base,quote=f.stem.split('-')
        data=json.loads(f.read_text())
        if venue=='ok':
            if data.get('code')!='0': continue
            data=data['data'][0]
            t=pd.to_datetime(int(data['ts']),unit='ms',utc=True)
            fees=[10,35]
        else:
            t=pd.to_datetime(int(data['timestamp']),unit='ns',utc=True)
            fees=[5 if quote=='USDC' else 25]
        assert t.strftime('%Y-%m-%d')=='2026-12-27'
        bid,ask=float(data['bids'][0][0]),float(data['asks'][0][0])
        assert 0<bid<ask
        mid=(bid+ask)/2
        for size in (166.67,1000):
            buy=fill(data['asks'],size/mid)
            sell=fill(data['bids'],size/mid)
            for fee in fees:
                loss=buy-sell+(buy+sell)*fee/10000 if buy and sell else None
                rows.append([venue,base,quote,t,size,fee,(ask-bid)*1e4/mid,buy,sell,loss,
                             loss/size*1e4 if loss is not None else None])
    return pd.DataFrame(rows,columns='venue coin quote utc size fee_bp spread_bp buy sell cost cost_bp'.split())

if __name__=='__main__':
    a=assess(sorted(p for p in Path('depth').glob('*.json') if p.name.startswith(('bv-','ok-'))))
    a.to_csv('depth.csv',index=False,float_format='%.8f')
    print(a.utc.min(),a.utc.max())
    print(a.groupby(['venue','quote','size','fee_bp']).cost_bp.agg(['count','min','median','max']))
