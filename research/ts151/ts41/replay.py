"""Reproduce the fixed #3254 diagnostic from the normalized snapshot."""
import sys
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from decimal import Decimal
from datetime import timedelta
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from residual import scores, positions, settle, summary
from audit import compare

MON=pd.date_range('2024-01-01','2024-12-30',freq='7D',tz='UTC')
DAY=pd.Timedelta(days=1)
D=86400000
end=1736208000000
index=pd.read_csv('index.csv')
cutoffs=index.groupby('symbol').settlement_ms.first().to_dict()
cutoffs['BLZUSDT']=1734944400000

def choose(prices,eligible):
    selections=[]
    for t in MON:
        use=eligible.loc[t].copy()
        use.loc[['BTCUSDT','ETHUSDT']]=True
        p=prices.loc[t-97*DAY:t,use].rename(columns={'BTCUSDT':'BTC','ETHUSDT':'ETH'})
        ranks=scores(p.pct_change(fill_method=None).iloc[1:])
        for model in ranks:
            w=positions(ranks[model])
            for s,x in w.items():
                selections.append((t+DAY,model,s,x,ranks.loc[s,model],len(ranks)))
    return pd.DataFrame(selections,columns=['entry','model','symbol','weight','score','pool'])

def decimal_check(ledger,weekly):
    import ts41_reference as ref
    events=pd.read_csv('funding.csv')
    errors=[]
    for (model,t),g in ledger.groupby(['model','entry']):
        k=(t-MON[0]).days//7
        _,a,b=ref.week_bounds(k)
        assert t==a
        pnl=Decimal(0)
        for r in g.itertuples():
            if not r.weight:continue
            exit_=min(b,pd.to_datetime(cutoffs.get(r.symbol,end+D),unit='ms',utc=True))
            e=events[(events.symbol==r.symbol)&(events.utc_ms>a.timestamp()*1000)&(events.utc_ms<=exit_.timestamp()*1000)]
            h=int(e.hours.iloc[0])
            assert e.hours.nunique()==1,(r.symbol,t,h)
            op=Decimal(str(r.open))
            p=ref.Position(1 if r.weight>0 else -1,Decimal('250')/op,op,
                (Decimal(str(r.low))+Decimal(str(r.high)))/2,
                dict(zip(e.utc_ms,e.mark)),dict(zip(e.utc_ms,e.rate)))
            pnl+=ref.position_pnl(p,a,exit_,'0.0011',timedelta(hours=h))['pnl']
        errors.append(abs(float(pnl)-1000*weekly.loc[(weekly.entry==t)&(weekly.model==model),'net'].item()))
    print('Claude check',len(errors),max(errors))
    assert max(errors)<1e-8

def run():
    data=pd.read_csv('ledger.csv',parse_dates=['entry'])
    for side in ['lower','upper','mid']:
        rows=[]
        for (model,t),g in data.groupby(['model','entry']):
            g=g.set_index('symbol')
            assert len(g)==4
            if side=='mid':ex=(g.low+g.high)/2
            else:ex=g.low.where((g.weight>0)==(side=='lower'),g.high)
            row=settle(g.weight,ex/g.open,g.cash/g.open)
            rows.append(dict(entry=t,model=model,**row))
        w=pd.DataFrame(rows)
        assert len(w)==106
        rank=summary(w)
        print(side,rank.to_string(index=False))
        pd.testing.assert_frame_equal(rank.reset_index(drop=True),pd.read_csv(side+'.csv'))
        if side=='mid':
            pd.testing.assert_frame_equal(w,pd.read_csv('weeks.csv',parse_dates=['entry']))
            print(compare(w).to_string(index=False))
            print(w.groupby('model').net.agg(['min','max','median',lambda x:(x>0).sum()]))
            if '--reference' in sys.argv:decimal_check(data,w)

def verify():
    for line in Path('SHA256SUMS').read_text().splitlines():
        digest,name=line.split()
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest,name
    p,v=[pd.read_csv(name+'.csv.gz',index_col=0,parse_dates=True,float_precision='round_trip') for name in ('prices','volumes')]
    assert p.index.equals(pd.date_range('2023-09-26','2025-01-07',tz='UTC'))
    assert p.columns.equals(v.columns) and p.index.equals(v.index)
    eligible=(p.rolling(98).count()==98)&(v.shift().rolling(30).median()>=1e7)
    picks=choose(p,eligible)
    pd.testing.assert_frame_equal(picks,pd.read_csv('choices.csv',parse_dates=['entry']))
    data=pd.read_csv('ledger.csv',parse_dates=['entry'])
    f=pd.read_csv('funding.csv')
    assert not f.duplicated(['symbol','utc_ms']).any()
    assert len(data)==len(picks)==424
    for r,q in zip(data.itertuples(),picks.itertuples()):
        s=r.symbol
        assert (r.entry,r.model,s)==(q.entry,q.model,q.symbol)
        a=int(r.entry.timestamp()*1000)
        b=min(a+7*D,cutoffs.get(s,end+D))
        if b<=a:
            assert s=='BLZUSDT' and r.status=='cash' and r.weight==r.cash==0
            continue
        assert q.weight==r.weight and np.isclose(p.loc[r.entry,s],r.open)
        flows=f[(f.symbol==s)&(f.utc_ms>a)&(f.utc_ms<=b)].sort_values('utc_ms')
        assert np.array_equal(np.diff(np.r_[a,flows.utc_ms]),flows.hours*3600000)
        assert b-flows.utc_ms.max()<flows.hours.iloc[-1]*3600000
        assert np.isclose((flows.rate*flows.mark).sum(),r.cash,atol=1e-12,rtol=1e-10)
        if b<a+7*D:
            ix=index[index.symbol==s]
            n=60 if b<1731312000000 else 30
            assert np.array_equal(ix.minute_ms,np.arange(b-n*60000,b,60000))
            assert np.allclose([ix.low.mean(),ix.high.mean()],[r.low,r.high])
        else:
            assert r.low==r.high and np.isclose(r.low,p.loc[r.entry+7*DAY,s])
if __name__=='__main__':
    verify()
    run()
