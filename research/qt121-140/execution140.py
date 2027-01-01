"""QT126–135. Frozen paper evidence and adverse cost diagnostics only."""
import csv
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
import math
from pathlib import Path
from statistics import median

from mt56 import inspect

PINS={
    'legs140.csv':'d223445886657a35855825fa3a5053c381742c1d5ad4c2f5a6c4ca4a28043915',
    'mt140.json':'aaac3fdeb8035046fc72081940f931de377cfe22671c3be96dc98c45cf64dbb6',
    'algo140.json':'29d3ca102b95607a38a67acd7db711c557e22006a82b8450876e868f63ad9c87',
    '../qt41-60/proxies.csv':'3aec24ef61c996682112463014c02ea97733c45d40a0194fda4c1c3b46090d15',
    '../qt81-100/snapshots.json':'b19ff5367e285c7a343c43120f4193187515fd9d658d1b6466ae12464c558ee8',
}


def read(name):
    raw=Path(name).read_bytes()
    if sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError('input revised '+name)
    if name.endswith('.json'):
        return json.loads(raw)
    return list(csv.DictReader(io.StringIO(raw.decode())))


def stress(gross, fees, notionals, bps):
    """Incremental adverse financing, one signed USD exposure per instrument and event."""
    if notionals is None or any(x is None for x in [gross,fees,bps,*notionals]):
        return None
    if (any(type(x) not in (int,float) or not math.isfinite(x) for x in [gross,fees,bps,*notionals])
            or fees<0 or bps<0):
        raise ValueError('invalid costs')
    return gross-fees-math.fsum(abs(x) for x in notionals)*bps/10000


def calc(a,b,funding,bp):
    return 1000*((b-a)-(a+b)*bp/10000)/a-funding


def algo(state,prior,legs,proxies):
    if (state['mode']!='paper' or state['live'] is not False or state['position'] is not None
            or state['market']!='ALGO-USDT-SWAP' or state['minutes']!=120 or state['initial']!=1000
            or any(state[k]!=prior[k] for k in ('closed','version','net','market'))
            or state['observed_until']<prior['observed_until']
            or not math.isclose(state['cash'],state['initial']+state['net'])
            or state['cash']!=state['equity'] or state['closed']!=len(proxies) or len(legs)!=2*len(proxies)):
        raise ValueError('audit new state')
    grouped={(r['start'],r['leg']):r for r in legs}
    if len(grouped)!=len(legs) or len({p['start'] for p in proxies})!=len(proxies):
        raise ValueError('duplicate')
    rows=[]
    for p in proxies:
        a,b=[grouped[p['start'],leg] for leg in ('entry','exit')]
        if (int(a['side'])!=1 or int(b['side'])!=-1 or int(p['side'])!=1 or
                not int(p['start'])==int(a['model'])<=int(a['receipt_or_log'])<int(b['model'])
                <=int(b['receipt_or_log'])<=state['observed_until']):
            raise ValueError('direction or timing')
        original=[float(r['reference']) for r in (a,b)]
        late=[float(r['minute_open']) for r in (a,b)]
        funding=float(p['funding'])
        model=calc(*original,funding,7)
        entry=calc(late[0],original[1],funding,7)
        proxy=calc(*late,funding,7)
        adverse=calc(*late,funding,14)
        if any(abs(x-float(p[k]))>1e-7 for k,x in [('model',model),('proxy7',proxy),('proxy14',adverse)]):
            raise ValueError('ledger discrepancy')
        rows.append((model,entry-model,proxy-entry,proxy,adverse))
    sums=list(map(math.fsum,zip(*rows)))
    if abs(sums[0]-state['net'])>1e-7 or any(r[k] for r in legs for k in ['quote_price','exchange_fill']):
        raise ValueError('new evidence')
    delays=[(int(r['receipt_or_log'])-int(r['model']))/60000 for r in legs]
    delta=[r[3]-r[0] for r in rows]
    return dict(observed_utc=datetime.fromtimestamp(state['observed_until']/1000,timezone.utc).isoformat(),
        elapsed_since_QT100_min=(state['observed_until']-prior['observed_until'])/60000,
        trades=len(rows),legs=len(legs),quotes=0,fills=0,delay_minutes_min_median_max=[min(delays),median(delays),max(delays)],
        paper_usdt=sums[0],entry_first_delta=sums[1],exit_second_delta=sums[2],minute7=sums[3],minute14=sums[4],
        minute7_better=sum(d>0 for d in delta),minute7_minus_model_without_largest_improvement=sum(delta)-max(delta),
        minute7_sign_flips=sum(r[0]*r[3]<0 for r in rows),verified_net=None,kelly=None)


def mt(snapshot):
    if snapshot['mode']!='paper' or snapshot['orders']!=0:
        raise ValueError('unexpected state')
    x=inspect([snapshot])
    amounts=[1000*w for w in snapshot['weights'].values()]
    nav=[1.]+[v for _,v in snapshot['curve']]
    return dict(as_of=x['as_of'],pending=x['pending_today'],model_pct=100*(nav[-1]-1),
        reported_costs_pct=snapshot['costsPct'],prior_date_model_pct=100*(nav[-2]-1),
        model_max_dd_pct=100*max(1-v/max(nav[:i+1]) for i,v in enumerate(nav)),
        elapsed_dates=x['elapsed_utc_dates'],unconfirmed_dates=len(x['unconfirmed_calendar_dates']),
        financing=[x['recorded_cells'],x['expected_cells']],missing_by_market=x['missing_by_market'],
        gross_usd_on_1000=math.fsum(map(abs,amounts)),net_usd_on_1000=math.fsum(amounts),
        single_event_delta_usd_by_bp={str(b):stress(0,0,amounts,b) for b in (1,2)},
        historical_financing=x['financing_paid'],verified_net=x['corrected_historical_net'],kelly=None)


if __name__=='__main__':
    prior=read('../qt81-100/snapshots.json')['v12-algo-120']
    report=dict(algo=algo(read('algo140.json'),prior,read('legs140.csv'),read('../qt41-60/proxies.csv')),
                mt=mt(read('mt140.json')))
    Path('execution140.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
