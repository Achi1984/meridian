"""Reopening study #2282. New York session clock, no daily fallback."""
import csv
import json
from datetime import datetime, timedelta
from math import isfinite
from pathlib import Path
from zoneinfo import ZoneInfo
import beta
import daily

NY=ZoneInfo('America/New_York')
HERE=Path(__file__).parent


def read_minutes():
    prices={'NQ':{},'ES':{}}
    for path in sorted(Path('.').glob('??_1min_*.csv')):
        series=prices[path.name[:2]]
        with path.open() as f:
            for r in csv.DictReader(f):
                t=datetime.fromisoformat(r['datetime'])
                if t.tzinfo is None or t.utcoffset()!=t.astimezone(NY).utcoffset():
                    raise ValueError('bad offset')
                key=t.timestamp()
                pair=float(r['open']),float(r['close'])
                if key%60 or key in series or not all(0<x<100000 and (4*x).is_integer() for x in pair):
                    raise ValueError((path,t,pair))
                series[key]=pair
    return prices


def interest(points,t):
    for item,cut in zip(points,(t,t+2700),strict=True):
        if not item or not 0<=cut-item[0]<=1800 or not 0<item[1]<float('inf'):
            return None
    return points[1][1]/points[0][1]-1


def signal(data,t):
    row={}
    for coin in ('btc','eth'):
        bars,oi=data[coin.upper()+'USDT'][str(t)]
        if len(bars)!=3 or any(not b or not all(isfinite(x) and x>0 for x in b) for b in bars):
            return None
        row[coin]=(bars[2][1]/bars[0][0]-1)*10000
        row[coin+'_vol']=sum(b[2] for b in bars)
        row[coin+'_oi']=interest(oi,t)
    return row


def window(series,t):
    if t-60 not in series:
        return 'no pre-close'
    if any(t+i*60 in series for i in range(60)):
        return 'no pause'
    if any(t+i*60 not in series for i in range(60,137)):
        return 'incomplete'
    return 'ok'


def weekday(prices,data):
    rows,coverage=[],[]
    for t in sorted(map(int,data['BTCUSDT'])):
        local=datetime.fromtimestamp(t,NY)
        if local.weekday()>3 or local.strftime('%H:%M:%S')!='17:00:00':
            raise ValueError(local)
        x=signal(data,t)
        for market,s in prices.items():
            key=dict(day=str(local.date()),market=market)
            status=window(s,t) if x else 'missing crypto'
            coverage.append(dict(**key,status=status))
            if status=='ok':
                rows.append(dict(**key,**x,move=(s[t+74*60][1]/s[t+3600][0]-1)*10000,
                                 entry=s[t+76*60][0],exit=s[t+136*60][0]))
    return rows,coverage


def weekend(prices):
    rows,coverage=[],[]
    with (HERE/'sundays.csv').open() as f:
        for r in csv.DictReader(f):
            d=datetime.fromisoformat(r.pop('day')).replace(tzinfo=NY,hour=18)
            friday=(d-timedelta(days=2,hours=1,minutes=1)).timestamp()
            t=d.timestamp()
            for market,s in prices.items():
                key=dict(panel='A',market=market,day=str(d.date()))
                needed=[friday,t,t+3600,t+299*60]
                missing=[name for name,k in zip(['fri','sun','entry','exit'],needed) if k not in s]
                coverage.append(dict(**key,status=','.join(missing) or 'ok'))
                if not missing:
                    rows.append(dict(**key,**{k:float(v) for k,v in r.items()},
                                     gap=(s[t][0]/s[friday][1]-1)*10000,
                                     entry=s[t+3600][0],exit=s[t+299*60][1]))
    return rows,coverage


def main():
    prices=read_minutes()
    from hashlib import sha256
    data={s:{**json.loads((HERE/(s+'0.json')).read_text()),
             **json.loads((HERE/(s+'240.json')).read_text())}
          for s in ('BTCUSDT','ETHUSDT')}
    if sha256(json.dumps(data).encode()).hexdigest()!='d796cbe3b882cae679c96dae56ca4d2288d9448f2e5ac4ccca815b99bd9a0a13':
        raise ValueError('crypto input changed')
    days,coverage=weekday(prices,data)
    beta.write('weekdays.csv',days)
    beta.write('coverage.csv',coverage)
    ledger,summary,diagnostics=daily.run(days)
    for name,rows in [('trades',ledger),('summary',summary),('diagnostics',diagnostics)]:
        beta.write(name+'.csv',rows)
    rows,coverage=weekend(prices)
    beta.write('sunday_coverage.csv',coverage)
    with open('panels.csv','w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    diagnostics,ledger,summary=beta.evaluate(beta.read('panels.csv'))
    beta.write('sunday_summary.csv',[r for r in summary if r['panel']=='A'])
    beta.write('sunday_trades.csv',ledger)
    beta.write('sunday_diagnostics.csv',diagnostics)


if __name__=='__main__':
    main()
