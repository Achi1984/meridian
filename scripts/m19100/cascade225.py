"""M19.221–225. Audit archived liquidations separately from spot price events."""
import csv
from datetime import datetime, timezone
from decimal import Decimal
import gzip
from pathlib import Path
import panel205 as p
from history import guard
from weeks import summarize

S=p.STEP
WINDOWS=(('2022-23',1643414400000,1704067200000),('2024-26',1706486400000,p.END))


def utc(t):
    guard(t)
    return datetime.fromtimestamp(t/1000,timezone.utc).isoformat()


def audit(root):
    guard()
    samples={}
    for path in sorted((Path(root)/'m194ctx').glob('*.csv.gz')):
        with gzip.open(path,'rt',encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                guard(int(r['timestamp'])//1000)
                date=utc(int(r['local_timestamp'])//1000)[:10]
                if r['exchange']!='binance-futures' or r['side'] not in ('buy','sell'):
                    raise ValueError('unexpected liquidation feed')
                key=r['symbol'],date
                samples[key]=samples.get(key,0)+1
    return samples


def drop(o,c):
    return Decimal(str(c))*100<=Decimal(str(o))*97


def simulate(data,start,stop,bp):
    guard(stop)
    if start%S or stop%S or not p.START<=start<stop<=p.END or bp not in (7,14):
        raise ValueError('bounds')
    fee=bp/10000
    cash=1000.
    trades=[]
    flat=start
    gap_days=set()
    no_entry_days=set()
    counts=dict(slots=(stop-start)//S,missing=0,no_volume=0,signals=0,
                busy=0,boundary=0,no_entry=0)
    for t in range(start,stop,S):
        if t not in data:
            gap_days.add(utc(t)[:10])
            counts['missing']+=1
            continue
        o,h,l,c,v=data[t]
        if v<=0:
            gap_days.add(utc(t)[:10])
            counts['no_volume']+=1
            continue
        if not drop(o,c):
            continue
        counts['signals']+=1
        decision=t+S
        entry=t+2*S
        end=entry+4*S
        if decision<flat:
            counts['busy']+=1
            continue
        if end>=stop:
            counts['boundary']+=1
            continue
        if entry not in data or data[entry][4]<=0:
            no_entry_days.add(utc(entry)[:10])
            counts['no_entry']+=1
            continue
        if end not in data or data[end][4]<=0:
            raise ValueError('unpriced exit '+utc(end))
        buy,sell=data[entry][0],data[end][0]
        budget=min(1000.,cash)
        size=budget/(1+fee)
        gross=size*(sell/buy-1)
        fees=fee*size*(1+sell/buy)
        pnl=gross-fees
        cash+=pnl
        trades.append(dict(start_utc=utc(t),signal_utc=utc(decision),open=o,close=c,
                           fall_pct=(c/o-1)*100,entry_utc=utc(entry),exit_utc=utc(end),
                           exit_ms=end,buy=buy,sell=sell,notional=size,gross=gross,
                           fees=fees,pnl=pnl,equity=cash))
        flat=end
    counts.update(gap_days=len(gap_days),gap_dates='|'.join(sorted(gap_days)),no_entry_days=len(no_entry_days))
    stats=summarize([(r['exit_ms'],r['pnl']) for r in trades],set())
    return dict(**counts,n=stats['n'],wins=sum(r['pnl']>0 for r in trades),
                weeks=stats['weeks'],net=stats['total'],ex5=stats['own'],
                realized_dd_pct=stats['dd_pct']),trades


def write(path,rows):
    with open(path,'w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def run(root=Path('/tmp')):
    print(audit(root))
    stats,details=[],[]
    for symbol in ('BTC','ETH'):
        data=p.candles(root,symbol)
        for period,start,stop in WINDOWS:
            for bp in (7,14):
                meta=dict(symbol=symbol,period=period,bp=bp)
                row,trades=simulate(data,start,stop,bp)
                stats.append(dict(**meta,**row))
                details.extend(dict(**meta,**r) for r in trades)
    write('cascade225.csv',stats)
    write('cascadetrades225.csv',details)


if __name__=='__main__':
    run()
