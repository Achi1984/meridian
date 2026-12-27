"""M20.106–110. As-of factors for the locked M20.81 trade cohort. Descriptive only."""
import csv
import hashlib
import io
import math
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from statistics import median, stdev

SHA = 'e4aa19d083c9bb1bc255cbcab2ea48122bc4944a2e7b20ffe46dc23c32e646b2'
DAY = 86400000
WINDOWS = {'early': (1643414400000,1704067200000),
           'OKX': (1706486400000,1796083200000)}
NAMES = ('funding_bp','vol_pct','efficiency')


def measures(closes, t):
    """20 simple daily returns and 20 signed price changes from 21 prior closes."""
    if type(t) is not int or not any(a <= t < b for a,b in WINDOWS.values()):
        raise ValueError('outside research window')
    d = t // DAY
    levels = [closes.get(i) for i in range(d-21,d)]
    if not all(type(p) in (float,int) and 0 < p < math.inf for p in levels):
        return None,None
    vol = stdev([y/x-1 for x,y in zip(levels,levels[1:])])*math.sqrt(365)*100
    distance = math.fsum(abs(y-x) for x,y in zip(levels,levels[1:]))
    return vol, (levels[-1]-levels[0])/distance if distance else None


def observations(root, source):
    import corr, risk51
    from context94 import prior_rate
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError('unverified trade cohort')
    panel = {}
    for symbol in ('ALGO',*corr.LONGS):
        quotes = panel[symbol] = {}
        for year in range(2022,2027):
            for m in range(1,13):
                month = f'{year}-{m:02}'
                if month <= '2026-11':
                    quotes.update(corr._read(corr._source(root,symbol,month),month))
    seen = set()
    for row in csv.DictReader(io.StringIO(raw.decode())):
        era, symbol = row['era'],row['symbol']
        t,bp = int(row['entry']),int(row['bp'])
        key = bp,symbol,t
        start,end = WINDOWS[era]
        if key in seen or not start<=t<int(row['last_exit'])<end or bp not in (7,14):
            raise ValueError('entry cohort')
        seen.add(key)
        _,rates = risk51.market(root,era,symbol)
        _,funding = prior_rate(rates,t)
        vol,eff = measures(panel[symbol],t)
        year = datetime.fromtimestamp(t/1000,timezone.utc).year
        yield (era,year,bp,row['leg'],row['outcome'],(funding,vol,eff))


def separation(wins,losses):
    """Probability a random winning observation exceeds a losing one, ties half."""
    if not wins or not losses:
        return None
    return sum((x>y)+.5*(x==y) for x in wins for y in losses)/(len(wins)*len(losses))


def rounded(x):
    return round(x,7) if x is not None else ''


def summary(data):
    groups=defaultdict(list)
    for era,year,bp,leg,result,features in data:
        for period in (era,str(year)):
            for sleeve in (leg,'both'):
                for name,x in zip(NAMES,features,strict=True):
                    groups[period,bp,sleeve,name].append((result,x))
    for group,rows in sorted(groups.items()):
        valid=[x for _,x in rows if x is not None]
        w=[x for r,x in rows if r=='win' and x is not None]
        l=[x for r,x in rows if r=='loss' and x is not None]
        stats=[median(g) if g else None for g in (valid,w,l)]
        yield (*group,len(rows),len(rows)-len(valid),len(w),len(l),
               *map(rounded,stats),rounded(separation(w,l)))


if __name__=='__main__':
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow('period bp sleeve factor total missing wins losses median win_median loss_median prob_win_higher'.split())
    writer.writerows(summary(observations(*map(Path,sys.argv[1:]))))
