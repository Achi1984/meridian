"""SA51–55. Separate sampled books from genuine signal and execution evidence."""
from collections import defaultdict
from datetime import datetime
import json
from pathlib import Path
from decimal import Decimal as D
from sa_algo import first

START=int(datetime.fromisoformat('2027-01-01T09:08:00+00:00').timestamp()//60)


def coverage(start,end,records):
    if type(start)!=int or type(end)!=int or start>=end:
        raise ValueError('range')
    obs=defaultdict(set)
    for minute,valid in records:
        if type(minute)!=int or type(valid)!=bool or not start<=minute<end:
            raise ValueError('record')
        obs[minute].add(valid)
    missing=explicit=valid_count=longest=streak=0
    for m in range(start,end):
        if obs.get(m)=={True}:
            valid_count+=1
            streak=0
        else:
            missing+=m not in obs
            explicit+=m in obs
            streak+=1
            longest=max(longest,streak)
    return dict(valid=valid_count,missing=missing,explicit=explicit,longest=longest)


def probe(row):
    x=row['raw']
    spec=x['spec']
    if (x['instrument']!='ALGO-USDT-SWAP' or spec['instId']!=x['instrument'] or
        spec['ctType']!='linear' or spec['ctValCcy']!='ALGO' or
        [D(spec[k]) for k in ['ctVal','ctMult','lotSz','minSz']]!=[10,1,1,1]):
        raise ValueError('instrument')
    b=x['book']
    book={k:[level[:2] for level in b[k]] for k in ('asks','bids')}
    book.update(request=x['request'],received=x['received'],asof=int(b['ts']))
    n=int(D(1000)/(10*D(book['asks'][0][0])))
    buy,sell=[first([book],x['request'],side,n) for side in ('asks','bids')]
    return dict(run=row['run'],minute=x['request']//60000,contracts=n,
                delay_from_slot_ms=x['received']-row['slot'],
                within_slot_60s=0<=x['request']-row['slot']<=x['received']-row['slot']<=60000,
                signal=x['signal'],round_trip_bp=float(10000*(buy-sell)/buy))


def report():
    data=json.loads(Path('sources51.json').read_text())
    old=json.loads(Path('algo_state.json').read_text())
    new=json.loads(Path('algo51.json').read_text())
    journals=[x for x in data if 'state' in x]
    if (len(journals)!=2 or any(x['events'] or x['state']!=new for x in journals)
        or any(old[k]!=new[k] for k in ['closed','net','market','mode','position','version'])
        or new['position'] is not None or new['mode']!='paper' or new['live'] is not False):
        raise ValueError('new evidence requires individual signal reconciliation')
    rows=[probe(r) for r in data if 'raw' in r and r['raw']['request']//60000>=START]
    if any(r['signal'] is not None for r in rows):
        raise ValueError('review signal')
    end=new['observed_until']//60000
    seen=[(r['minute'],True) for r in rows if r['minute']<end]
    return dict(first_full_minute=START,account_exclusive_end=end,
                incremental_closed=new['closed']-old['closed'],observations=rows,
                ts81_only_before_account_end=coverage(START,end,seen),
                historical_paper_net=new['net'],verified_new_pairs=0,
                executable_net=None,continuous_book_evidence=False)


if __name__=='__main__':
    print(json.dumps(report(),indent=2))
