"""ECO152–153. No credentials. Paper prices compared to the supplied OKX candle opens."""
from pathlib import Path
from decimal import Decimal as D
import json

root = Path(__file__).resolve().parents[1]
def data(path):
    return json.loads(path.read_bytes(),parse_float=D)
def require(cond,label):
    if not cond:
        raise ValueError(label)
def market(c):
    obj=data(root/'raw155'/(c+'.json'))
    require(obj['code']=='0' and len(obj['data'])==64,c)
    table={}
    for i,bar in enumerate(obj['data']):
        t=int(bar[0])
        require(t==1798008300000-i*900000 and bar[-1]=='1',c)
        op,hi,lo,cl=map(D,bar[1:5])
        require(0<lo<=min(op,cl)<=max(op,cl)<=hi,c)
        table[t]=op
    return table
def verify():
    events={'ETC':1797978600000,'ENA':1797979500000,'ICP':1797979500000}
    prices={c:market(c) for c in ('BTC','ETH',*events)}
    windows=[(1797975000000,1797978600000),(1797979500000,1797993900000)]
    moves=[dict(start=a,end=b,pct={c:100*(p[b]-p[a])/p[a] for c,p in prices.items()}) for a,b in windows]
    trades=[]
    seen=set()
    files=sorted(root.glob('raw135/acct/v12-*.json'))
    require(len(files)==21,'scope')
    for f in files:
        acct=f.stem
        s=data(f)
        require(s['live']==False and s['observed_until']<1798758000000,acct)
        dirs=[root/d/acct for d in ['raw80','raw130','raw135/new']]
        if acct=='v12-maker108':
            dirs.append(root/'raw85/events')
        for d in dirs:
            for path in sorted(d.glob('*.json')):
                for row in data(path):
                    if row['action']!='exit':
                        continue
                    p=row.get('position',row)
                    c=row.get('coin') or s['market'].split('-')[0]
                    t=p['at']
                    if events.get(c)!=t:
                        continue
                    end=row.get('exit_time',row['at'])
                    require((acct,c) not in seen and s['start']<=t<end<=s['observed_until'],acct)
                    seen.add((acct,c))
                    a,b=prices[c][t],prices[c][end]
                    require(a==p['entry'] and b==row.get('price',p.get('mark')),path)
                    q=p['qty'] if 'qty' in p else p['amount']/a
                    principal=a*q
                    gross=q*(b-a)
                    fee=row['cost'] if 'cost' in row else p['entry_fee']+row['exit_fee']
                    funding=p['funding']
                    net=gross-fee-funding
                    require(abs(net-row['net'])<D('1e-8') and abs(fee-q*(a+b)*D('.0007'))<D('1e-8'),path)
                    trades.append(dict(acct=acct,coin=c,start=t,end=end,op=a,close=b,principal=principal,gross=gross,fee=fee,funding=funding,net=net))
    require([sum(r['coin']==c for r in trades) for c in events]==[4,4,5],'count')
    totals={k:sum(r[k] for r in trades) for k in ['principal','gross','fee','funding','net']}
    return dict(moves=moves,totals=totals,trades=trades)
if __name__=='__main__':
    print(json.dumps(verify(),indent=2,default=str))
