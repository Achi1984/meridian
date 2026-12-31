"""Public market and paper metadata only. Each run writes an independent record."""
from concurrent.futures import ThreadPoolExecutor
from capture import now, json, subprocess
from depth import spec,collect,walk
import sys
SLOT=900000
MARKETS={'ALGO-USDT-SWAP':1000,'WLD-USDT-SWAP':100}
PAPER={'ALGO120':'v12-algo-120/state.json','ALGO240':'v12-algo-240/state.json',
       'WLD':'paper-dashboard-data/wld-breakout-forward.json'}

def paper(name):
    url='https://raw.githubusercontent.com/Achi1984/meridian/'+PAPER[name]
    r=json.loads(subprocess.check_output(['curl','-fsS','--max-time','15',url]))
    if name=='WLD':
        if r['orders_placed'] is not False or r['instrument']!='WLD-USDT-SWAP':
            raise ValueError('paper schema')
        a=r['accounts']['baseline']
        return dict(open=a['position'] is not None,closed=len(a['ledger']),asof=r['observed_ms'],received=now())
    if r['live'] is not False or r['mode']!='paper' or r['market']!='ALGO-USDT-SWAP' or r['minutes']!=int(name[4:]):
        raise ValueError('paper schema')
    return dict(open=r['position'] is not None,closed=r['closed'],asof=r['observed_until'],received=now())

def sample(name):
    try:
        if name in PAPER:
            return paper(name)
        x=collect(name,spec(name))
        sides=[walk(x,s,MARKETS[name]) for s in ('buy','sell')]
        return dict(raw=x,sides=sides,usable=all(s['state']=='snapshot' for s in sides))
    except Exception as e:
        return dict(gap=type(e).__name__)

def coverage(rows,start,stop):
    """UTC quarter hours, [start,stop). First scheduled run per slot only."""
    if start%SLOT or stop%SLOT or start>=stop:
        raise ValueError('range')
    seen=set()
    counts={k:0 for k in MARKETS}
    duplicates=late=0
    for r in sorted(rows,key=lambda x:x['start']):
        if r['source']!='schedule' or not start<=r['start']<stop:
            continue
        slot=r['start']//SLOT*SLOT
        if slot in seen:
            duplicates+=1
            continue
        seen.add(slot)
        if r['start']-slot>300000:
            late+=1
            continue
        for k in counts:
            data=r['observations'].get(k,{})
            if data.get('usable') and r['start']<=data['raw']['received']<slot+SLOT:
                counts[k]+=1
    return dict(expected=(stop-start)//SLOT,missing=(stop-start)//SLOT-len(seen),
                duplicates=duplicates,late=late,usable=counts,verified_fills=None)

if __name__=='__main__':
    source=sys.argv[1] if len(sys.argv)>1 else 'manual'
    start=now()
    with ThreadPoolExecutor(5) as pool:
        keys=list(MARKETS)+list(PAPER)
        obs=dict(zip(keys,pool.map(sample,keys)))
    print(json.dumps(dict(schema=1,start=start,source=source,observations=obs,fill=None),allow_nan=False))
    if any('gap' in v for v in obs.values()) or not all(obs[k]['usable'] for k in MARKETS):
        sys.exit(1)
