"""BTC91–96. Public event-day measurements only."""
import csv
from decimal import Decimal, InvalidOperation
from io import TextIOWrapper
from pathlib import Path
from zipfile import ZipFile
from math import prod, isfinite
from fetch100 import source, fetch


def read(d,k,pins):
    url=source(d,k)
    if 'MISSING '+url in pins:
        return []
    if fetch(url) not in pins:
        raise ValueError(url)
    with ZipFile('data/'+url.split('/')[-1]) as z:
        name,=z.namelist()
        with z.open(name) as f:
            return list(csv.DictReader(TextIOWrapper(f)))


def pair(rows,d):
    result=[]
    for clock in ('00:05:00','00:15:00'):
        vals=[r.get('sum_open_interest') for r in rows if r.get('symbol')=='BTCUSDT'
              and r.get('create_time')==d+' '+clock]
        if len(vals)!=1:
            return None
        try:
            n=Decimal(vals[0])
        except (InvalidOperation,TypeError):
            return None
        if not n.is_finite() or n<=0:
            return None
        result.append(n)
    return result


def depth(rows,d):
    # Last paired observation strictly before decision, at most 60s old.
    book={}
    for r in rows:
        t=r['timestamp']
        if d+' 00:14:00'<=t<d+' 00:15:00' and float(r['percentage']) in (-1,1):
            book.setdefault(t,{}).setdefault(str(int(float(r['percentage']))),[]).append(float(r['notional']))
    for t,b in sorted(book.items(),reverse=True):
        if all(len(b.get(k,[]))==1 and isfinite(b[k][0]) and b[k][0]>0 for k in ('-1','1')):
            return t,b['-1'][0],b['1'][0]
    return None,None,None


def write(name,rows):
    with open(name,'w') as f:
        out=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def measure():
    pins=set(Path('pins100.txt').read_text().splitlines())
    with open('../btc81-90/events90.csv') as f:
        events=list(csv.DictReader(f))
    out=[]
    for e in events:
        d=e['date']
        x=pair(read(d,'metrics',pins),d)
        stamp,bid,ask=depth(read(d,'bookDepth',pins),d)
        out.append(dict(date=d,side=e['side'],reason=e['reason'],failed72=e['failed72'],
            oi05=x[0] if x else None,oi15=x[1] if x else None,
            rising=int(x[1]>x[0]) if x else None,depth_time=stamp,bid_usdt=bid,ask_usdt=ask))
    write('signals.csv',out)
    return out


def pct(values):
    return 100*(prod(1+.01*v for v in values)-1)


def report(events):
    with open('../btc81-90/portfolios.csv') as f:
        pnl={(r['date'],int(r['bp'])):float(r['hold']) for r in csv.DictReader(f)}
    out=[]
    for y in ('2024','2025','2026'):
        for side in ('both','1','-1'):
            sample=[e for e in events if e['date'].startswith(y) and e['reason']=='observed'
                    and e['rising'] is not None and side in ('both',e['side'])]
            for bp in (11,22):
                def results(g):
                    return [pnl[e['date'],bp] for e in g]
                base=pct(results(sample))
                for flag in (1,0):
                    g=[e for e in sample if e['rising']==flag]
                    r=results(g)
                    out.append(dict(year=y,side=side,bp=bp,rising=flag,paired=len(sample),
                        n=len(g),failed=sum(int(e['failed72']) for e in g),all_pct=base,
                        selected_pct=pct(r),delta_pp=pct(r)-base,
                        without_best_pct=pct(sorted(r)[:-1]) if len(r)>1 else None,
                        depth_n=sum(e['depth_time'] is not None for e in g)))
    write('results100.csv',out)


if __name__=='__main__':
    report(measure())
