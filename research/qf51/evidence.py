"""QF55–59. Offline evidence checks. No external actions."""
import csv, json, math
from decimal import Decimal as D
from datetime import datetime, timezone
from statistics import median
from shared import HERE,prior,CAP

# First full ISO week after the preregistration on Dec 31, 2026.
FIRST = int(datetime(2027,1,4,tzinfo=timezone.utc).timestamp()*1000)
WEEK = 604800000


def liquidation_distance(mark, liquidation, side):
    """Only for externally supplied, same-position prices at the same time."""
    if (side not in (-1,1) or not all(isinstance(v,(float,int)) and math.isfinite(v) and v>0
                                        for v in (mark,liquidation))):
        return None
    return side*(mark-liquidation)/mark


def book_capacity(row,side,nominal):
    spec = row['spec']
    b = row['book']
    if not (row['request']<=int(b['ts'])<=row['received'] and spec['state']=='live'
            and spec['instId']==row['instrument'] and spec['ctType']=='linear'):
        raise ValueError('book or timestamp mismatch')
    book = b[side]
    unit = D(spec['ctVal'])*D(spec['ctMult'])*D(spec['lotSz'])
    available = D(str(nominal))
    spent = D(0)
    count = levels = 0
    prev = None
    for p,q,*_ in book:
        px,size = D(p),D(q)
        if px<=0 or size<0 or (prev is not None and
          (px<=prev if side=='asks' else px>=prev)):
            raise ValueError('invalid levels')
        prev = px
        n = min(int(size/D(spec['lotSz'])),int((available-spent)/(px*unit)))
        if not n:
            break
        spent += n*px*unit
        count += n
        levels += 1
        if n*D(spec['lotSz'])<size:
            break
    return dict(lots=count,levels=levels,volume_usdt=float(spent),
                minimum_met=count*D(spec['lotSz'])>=D(spec['minSz']),fill_confirmed=False)


def forward_week(start,now,rows):
    """Require one complete auditable snapshot per minute and arm. No interpolation."""
    if start<FIRST or (start-FIRST)%WEEK or now<start+WEEK:
        return False
    seen = set()
    for r in rows:
        try:
            t,arm = r['ms'],r['arm']
            if (arm not in ('ALGO-120','ALGO-240','WLD') or not start<=t<start+WEEK
                    or t%60000 or (arm,t) in seen or r['rule']!='QF51-v1'
                    or not t<=r['received']<t+60000 or r['received']>now
                    or r['complete'] is not True):
                return False
            for k in ('mark','bid','ask','bid_size','ask_size'):
                if not math.isfinite(r[k]) or r[k]<=0:
                    return False
            if r['bid']>=r['ask'] or not t<=r['exchange_ms']<=r['received']:
                return False
            if r['order'] is not False and (r['order'] is not True or not r['fill_id']
                     or not math.isfinite(r['fill']) or r['fill']<=0
                     or not math.isfinite(r['qty']) or r['qty']<=0):
                return False
            seen.add((arm,t))
        except (KeyError,TypeError,ValueError):
            return False
    return len(seen)==3*7*1440


def report():
    prior.check(HERE/'depth.json','63f21a5e5e5d742d60d7a7ca2148a8e82d3c1581975b6da955d97ee4ca48c143')
    with (HERE.parent/'ts61/legs.csv').open() as f:
        rows=[r for r in csv.DictReader(f) if r['leg']!='open']
    timing={}
    for arm in ('ALGO-120','ALGO-240','WLD'):
        subset=[r for r in rows if r['strategy']==arm]
        timing[arm]={k:median(float(r['delay_min']) for r in subset if r['leg']==k)
                     for k in ('entry','exit')}
        timing[arm]['fills']=sum(bool(r['exchange_fill']) for r in subset)
        timing[arm]['liquidation_distance']=None
    books = {r['instrument']:{k:book_capacity(r,k,min(CAP,100 if r['instrument'].startswith('WLD') else CAP))
                             for k in ('asks','bids')}
             for r in json.loads((HERE/'depth.json').read_text())}
    return dict(model_delay_min=timing,unrelated_depth_snapshot=books,first_week_ms=FIRST,
                complete_weeks_at_registration=0,forward_result=None)


if __name__=='__main__':
    print(json.dumps(report(),indent=2))
