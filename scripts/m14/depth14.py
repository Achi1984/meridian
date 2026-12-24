"""Reconcile prior quotes to M13 mix. Quote coverage is not execution."""
import json
from datetime import date
import pandas as pd
from book14 import levels,sweep,D
from study14 import ROOT,save

def run():
    data=pd.concat(pd.read_csv(ROOT/f'ok85/ledger{i}.csv') for i in range(7))
    mix=data.query("share==0.5 and status=='proxy' and bp==10").set_index(['venue','coin','day'],verify_integrity=True)
    records=[]
    for i in range(8):
        with open(f'archive{i}.jsonl') as f:
            for a in map(json.loads,f):
                k=a['venue'],a['coin'],a['day']
                r=mix.loc[k]
                row=dict(venue=k[0],coin=k[1],day=k[2],amount=r.amount,status='missing')
                records.append(row)
                if a['error']: continue
                age=(date.fromisoformat(k[2])-date(1970,1,1)).days*86400000-a['ts_ms']
                if not 0<age<=300000 or k[2]>'2026-11-25': raise ValueError(k)
                row['age_ms']=age
                if k[0]=='Binance':
                    row.update(bid1=a['bid1'],ask1=a['ask1'],status='band' if a['bid1']>=r.amount else 'thin')
                else:
                    bid,ask=levels(a['bids'],-1),levels(a['asks'],1)
                    if bid[0][0]>=ask[0][0]: raise ValueError(k)
                    spread=20000*(ask[0][0]-bid[0][0])/(ask[0][0]+bid[0][0])
                    fill=sweep(bid,D(str(int(r.lots))))
                    buy=sweep(ask,D(str(int(r.lots))))
                    row.update(status='covered' if fill else 'thin',spread_bp=float(spread),
                               sell_levels=fill[1] if fill else None,buy_levels=buy[1] if buy else None,
                               sell_vwap=float(fill[0]) if fill else None,buy_vwap=float(buy[0]) if buy else None)
    a=pd.DataFrame(records)
    if len(a)!=len(mix) or a.duplicated(['venue','coin','day']).any(): raise ValueError('coverage')
    save(a,'depth')
    print(a.groupby(['venue','status']).size())
    print(a.groupby('venue').age_ms.median(),a.spread_bp.median(),a.sell_levels.max(),a.buy_levels.count())
if __name__=='__main__': run()
