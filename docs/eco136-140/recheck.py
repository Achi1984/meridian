"""ECO137/139. Frozen operational evidence only. No account or network access."""
from pathlib import Path
from decimal import Decimal as D
from datetime import datetime
from zoneinfo import ZoneInfo
from collections import defaultdict
import json

root = Path(__file__).resolve().parents[1]
def load(path):
    return json.loads(path.read_bytes(), parse_float=D)

def validate(ok):
    if not ok:
        raise ValueError('inconsistent journal or scope')

def local(t):
    return datetime.fromtimestamp(t/1000,ZoneInfo('Europe/Vienna')).isoformat()

def notional(p):
    gross=p['qty']*p['entry'] if 'qty' in p else p['amount']
    validate(gross>0 and abs(p.get('amount', gross)-gross)<D('1e-8'))
    return gross.quantize(D('0.00000001'))

def derive():
    loans={}
    closed=defaultdict(dict)
    states=list(sorted((root/'raw135/acct').glob('v12-*.json')))
    validate(len(states)==21)
    for f in states:
        account=f.stem
        s=load(f)
        end=s['observed_until']
        validate(not s['live'] and 1767225600000<=end<1798758000000)
        sym=s.get('market','').split('-')[0]
        dirs=[root/b/account for b in ['raw80','raw130','raw135/new']]
        if account=='v12-maker108':
            dirs.append(root/'raw85/events')
        results=[]
        for folder in dirs:
            for file in sorted(folder.glob('*.json')):
                for trade in load(file):
                    if trade['action']!='exit':
                        continue
                    p=trade.get('position',trade)
                    ticker=trade.get('coin') or sym
                    start=p['at']
                    finish=trade.get('exit_time',trade['at'])
                    key=(account,ticker,start)
                    validate(ticker and s['start']<=start<finish<=end and key not in loans)
                    gross=notional(p)
                    loans[key]=(finish,gross)
                    qty=p.get('qty',gross/p['entry'])
                    proceeds=qty*(trade['price'] if 'price' in trade else p['mark'])
                    margin=proceeds-qty*p['entry']-p['funding']-(trade['cost'] if 'cost' in trade else p['entry_fee']+trade['exit_fee'])
                    validate(abs(trade['net']-margin)<D('1e-7'))
                    results.append(trade['net'])
                    closed[ticker,start][account]=trade['net']
        validate(len(results)==s['closed'])
        validate(abs(sum(results)-s.get('realized',s['net']))<D('1e-7'))
        holdings=s.get('positions',{}) if not s.get('position') else {sym:s['position']}
        for ticker,p in holdings.items():
            key=(account,ticker,p['at'])
            validate(key not in loans and s['start']<=p['at']<=end)
            loans[key]=(None,notional(p))
    return loans,closed

def summary():
    loans,closed=derive()
    open_items={a:n for (a,c,t),(e,n) in loans.items() if e is None and c=='ALGO'}
    moving=defaultdict(list)
    for (a,c,t),(e,n) in loans.items():
        moving[t].append((c,n))
        if e is not None:
            moving[e].append((c,-n))
    peak=single=D(0)
    by_coin=defaultdict(D)
    for when in sorted(moving):
        for coin,amount in moving[when]:
            by_coin[coin]+=amount
        validate(min(by_coin.values())>=0)
        amount=sum(by_coin.values())
        if amount>peak:
            peak=amount
            peak_record={'vienna':local(when),'epoch_ms':when,'amount':peak,'coins':{k:v for k,v in by_coin.items() if v},
                         'pnl_at_minus_1pct':-peak/100,'pnl_at_minus_5pct':-peak/20}
        for coin,n in by_coin.items():
            if n>single:
                single=n
                single_record={'vienna':local(when),'epoch_ms':when,'coin':coin,'amount':single}
    def loss(multiple):
        (ticker,ts),items=min(((k,v) for k,v in closed.items() if len(v)>=multiple),key=lambda kv:sum(kv[1].values()))
        return {'coin':ticker,'epoch_ms':ts,'vienna':local(ts),'net':sum(items.values()),'accounts':items}
    return {'gross_peak':peak_record,'coin_peak':single_record,'open_algo':open_items,'open_algo_sum':sum(open_items.values()),
            'worst_group':loss(1),'worst_multi':loss(2),'closed':sum(map(len,closed.values())),'distinct_closed':len(closed)}
if __name__=='__main__':
    print(json.dumps(summary(),indent=2,default=str))
