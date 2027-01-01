"""Public observations, offline only. Book sweeps do not substitute for trades."""
from collections import Counter
import csv
from decimal import Decimal as D
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from algo51 import probe
from sa_algo import first,validate
from mt31 import exposure,GROUPS
from mt56 import report


def pinned(path,expected):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError('input changed '+path)
    return raw.decode()


def legs():
    raw=pinned('legs.csv','44ff0f0560cb3c30b31c80cadb376924632caf2c260bf86144bd6e83b604c03d')
    rows=[r for r in csv.DictReader(raw.splitlines()) if r['strategy']=='ALGO-120']
    if (len(rows)!=18 or len({(r['start'],r['leg']) for r in rows})!=18 or
        any(r['quote_price'] or r['exchange_fill'] for r in rows)):
        raise ValueError('review execution evidence')
    out={}
    for side in ['entry','exit']:
        items=[r for r in rows if r['leg']==side]
        adverse=[float(r['adverse_bp']) for r in items]
        delay=[float(r['delay_min']) for r in items]
        out[side]=dict(count=len(items),median_delay_min=median(delay),max_delay_min=max(delay),
            unfavorable=sum(v>0 for v in adverse),median_adverse_bp=median(adverse),worst_bp=max(adverse))
    return out,max(int(r['receipt_or_log']) for r in rows)


def assess(book):
    asks,bids=validate(book)
    n=int(D(1000)/(10*asks[0][0]))
    buy,sell=(first([book],book['request'],side,n) for side in ('asks','bids'))
    spread=(asks[0][0]-bids[0][0])/asks[0][0]
    total=(buy-sell)/buy
    return dict(contracts=n,spread_bp=float(10000*spread),sweep_bp=float(10000*total),
                extra_bp=float(10000*(total-spread)),latency_ms=book['received']-book['request'])


def liquidity():
    hist,last=legs()
    raw=pinned('../sa21-40/minutes26.jsonl','cae03178076285e9c702fe485b8cf46e7911d885def7be21e187108255c2a59f')
    rows=[json.loads(line) for line in raw.splitlines()]
    stats=[]
    errors=Counter()
    for _,_,request,_,asof,received,asks,bids in rows:
        if request<=last+60000:
            raise ValueError('review matching opportunity')
        try:
            stats.append(assess(dict(request=request,asof=asof,received=received,asks=asks,bids=bids)))
        except ValueError as exc:
            errors[str(exc)]+=1
    old=json.loads(pinned('../sa41-60/sources51.json','f1cc6b90521592ee8c53d632ea24b37df7fae4e51475b5d46607055228e9769e'))
    new=json.loads(pinned('samples.json','3fda200e0452c131ff08e3fb18f56196a211db06187af642894323e4e33809db'))
    recent=[]
    for r in old+new:
        if 'raw' not in r:
            continue
        if r['raw']['request']<=last+60000 or r['raw']['signal'] is not None:
            raise ValueError('review signal')
        try:
            recent.append(probe(r))
        except ValueError as e:
            recent.append(dict(run=r['run'],excluded=str(e)))
    account=new[-1]
    if account['event_count'] or not account['flat'] or account['state']['live']:
        raise ValueError('review account')
    return dict(legs=hist,matched_pairs=0,execution_net=None,paper=account['state'],
        old_books=len(rows),valid=len(stats),excluded=dict(errors),
        median={k:median(r[k] for r in stats) for k in stats[0]},
        max_sweep_bp=max(r['sweep_bp'] for r in stats),ts81=recent)


def mt():
    audit=report()
    weights=json.loads(Path('mtlatest.json').read_text())['weights']
    totals=exposure(weights)
    gross={g:sum(abs(weights[m]) for m in members) for g,members in GROUPS.items()}
    combined=sum(gross.values())
    return dict(as_of=audit['as_of'],gross_pct=totals['gross_pct'],net_pct=totals['net_pct'],
        by_group_pct={g:100*v for g,v in gross.items()},
        gross_share_pct={g:100*v/combined if combined else None for g,v in gross.items()},
        financing_cells=[audit['recorded_cells'],audit['expected_cells']],
        corrected_net=audit['corrected_historical_net'],correlation_to_re134=None)


if __name__=='__main__':
    Path('evidence.json').write_text(json.dumps(dict(algo=liquidity(),mt=mt()),allow_nan=False,indent=2)+'\n')
