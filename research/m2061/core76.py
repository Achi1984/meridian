"""M20.76–80. Offline cash-rotation sleeves and synchronized USD comparison."""
import csv
from datetime import datetime, timezone, time
from hashlib import sha256
from math import isfinite
from pathlib import Path
import sys

import portfolio
import core56

# Pin the cash-control file to prevent accidental reuse of the ALGO-overlap journal.
CASH_SHA = '54ba3ab82d24ec920586de65dffbe52fb2594d89e1e7b9f47ddab7e25c9569c4'
NAMES = {'algo_half':'algo','183_half':'183'}


def calendar(era):
    start,end=core56.WINDOWS[era]
    return [start+i*core56.DAY for i in range((end-start).days+1)]


def read_cash(path):
    raw=Path(path).read_bytes().replace(b'\r\n',b'\n')
    if sha256(raw).hexdigest()!=CASH_SHA:
        raise ValueError('unverified cash scenario')
    groups={(era,bp):{} for era in core56.WINDOWS for bp in (7,14)}
    for row in csv.DictReader(raw.decode().splitlines()):
        d=datetime.strptime(row['date'],'%Y-%m-%d').date()
        if portfolio.cycle(d)!=row['era']:
            raise ValueError('wrong period')
        book=groups[row['era'],int(row['bp'])].setdefault(d,{})
        key=NAMES[row['base']]
        nav=float(row['nav'])
        if key in book or not isfinite(nav) or nav<=0:
            raise ValueError('duplicate or invalid NAV')
        book[key]=nav
    return groups


def crypto(era, marks):
    """The UTC day d is valued at the next midnight. Each sleeve starts at 500 USDT."""
    dates=calendar(era)
    if set(marks)!=set(dates):
        raise ValueError('incomplete crypto dates')
    prev={'183':500., 'algo':500.}
    out={}
    for d in dates:
        row=marks[d]
        if (row.keys()!=prev.keys() or
                not all(type(x) in (float,int) and isfinite(x) and x>0 for x in row.values())):
            raise ValueError('incomplete cash sleeves')
        out[d]={k:row[k]/prev[k]-1 for k in prev}
        prev=row
    return out


def synchronized(era,bp,marks,re_usd,usdt_per_usd):
    """Inputs for the same cost case. USD NAV and USDT/USD at exact 00:00 UTC endpoints."""
    returns=crypto(era,marks)
    dates=list(returns)
    def midnight(d):
        return datetime.combine(d,time.min,timezone.utc)
    boundaries=[midnight(d) for d in dates]+[midnight(dates[-1]+core56.DAY)]
    for series in (re_usd,usdt_per_usd):
        if set(series)!=set(boundaries) or not all(type(x) in (int,float) and isfinite(x) and x>0
                                                   for x in series.values()):
            raise ValueError('missing or invalid synchronized USD or FX observation')
    fx={dates[0]-core56.DAY:usdt_per_usd[boundaries[0]]}
    for d,a,b in zip(dates,boundaries[:-1],boundaries[1:]):
        returns[d]['RE134']=re_usd[b]/re_usd[a]-1
        fx[d]=usdt_per_usd[b]
    return core56.compare(era,bp,returns,fx)


def controls(path):
    for (era,bp),book in read_cash(path).items():
        days=list(crypto(era,book).items())
        for monthly in (False,True):
            stats=portfolio.simulate(days,1000,bp,'pair',monthly)
            yield (era,bp,'monthly' if monthly else 'initial',len(days),len(days)+1,
                   round(stats['net'],6),round(stats['dd']*100,6),
                   round(stats['transfer_fees'],6),'missing_utc_re134_and_fx')


if __name__=='__main__':
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('era side_bp cash_pair days boundaries_required crypto_net_USDT daily_DD_pct external_cost_USDT combined_status'.split())
    out.writerows(controls(sys.argv[1]))
