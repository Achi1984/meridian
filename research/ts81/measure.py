"""Entry point. Early wake-up is never treated as an early quote."""
from concurrent.futures import ThreadPoolExecutor
import os,json,time
from observe import now,sample,MARKETS,PAPER
from timing import target,classify

def measure(source,cron,attempt):
    launched=now()
    scheduled=source=='schedule'
    if scheduled and attempt!=1:
        raise ValueError('cannot reassign retry to a new interval')
    slot=target(launched,cron) if scheduled else None
    if scheduled:
        while now()<slot:
            time.sleep(max(0,min(1,(slot-now())/1000)))
    start=now()
    with ThreadPoolExecutor(5) as pool:
        keys=list(MARKETS)+list(PAPER)
        obs=dict(zip(keys,pool.map(sample,keys)))
    row=dict(schema=2,source=source,cron=cron,launched=launched,start=start,
             slot=slot,observations=obs,fill=None)
    row['quality']={k:classify(slot,row,k) for k in MARKETS}
    return row

if __name__=='__main__':
    r=measure(os.getenv('SOURCE','manual'),os.getenv('TRIGGER',''),int(os.getenv('GITHUB_RUN_ATTEMPT','1')))
    print(json.dumps(r,allow_nan=False))
    if any('gap' in v for v in r['observations'].values()) or not all(r['observations'][k]['usable'] for k in MARKETS):
        raise SystemExit(1)
