"""M19.17. Pure offline decisions, no keys, network or process control."""
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
from math import isclose, isfinite
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "m19" / "health"))
from health import age, before_limit, check, LIMIT, northflank, stamp

UTC=timezone.utc

def clock():
    return before_limit(datetime.now(UTC))

def restart(now, attempts, *, lock_held, ledger_complete):
    """Oldest first. A retry requires an independently verified ledger and lock."""
    age(clock(),now)
    if now+timedelta(seconds=15)>=LIMIT: return "stop_cutoff"
    if lock_held is not True: return "stop_no_lock"
    if ledger_complete is not True or not attempts: return "stop_no_history"
    times=[stamp(r['at']) for r in attempts]
    if times!=sorted(set(times)): return "stop_order"
    elapsed=age(now,times[-1])
    if any((b-a).total_seconds()<1200 for a,b in zip(times,times[1:])):
        return "stop_overlap"
    recent=[r for t,r in zip(times,attempts) if t>now-timedelta(days=1)]
    if any(r["status"] in (401,403,429) for r in recent): return "stop_http"
    if attempts[-1]["status"] in (401,403,429): return "stop_http"
    if len(recent)>=72: return "stop_quota"
    status=attempts[-1]['status']
    if type(status)!=int or not (status in (0,-1,-2,200) or 500<=status<=599):
        return "stop_status"
    if status==-2: return "stop_schema"
    if status==200 and (type(attempts[-1].get("valid"))!=int or not 1<=attempts[-1]["valid"]<=30):
        return "stop_coverage"
    if elapsed<1200: return "wait"
    return "retry_due" if status!=200 else "cycle_due"

def recovery(now,attempts,boot):
    """Correlate only an explicitly observed new instance, never backend uptime."""
    age(clock(),now)
    if not boot or not boot.get('instance'): return 'unknown'
    t=stamp(boot['at'])
    since=age(now,t)
    for r in attempts:
        at=stamp(r['at'])
        age(now,at)
        if at>=t and r.get('instance')==boot['instance'] and r['status']==200 and 0<r['valid']<=30:
            return 'observed_after_boot'
    return 'overdue' if since>2400 else 'pending'

def good(x):
    return type(x) in (float,int) and isfinite(x) and x>0

def screen(row, now, capture):
    if row['fresh'] is not True or not row.get('observedAt'): return 'stale'
    quote=stamp(row['observedAt'])
    if quote>capture or age(now,quote)>1800: return 'stale'
    if not good(row['metrics']['priceUsd']): return 'price'
    window=row['intervals']
    if row['candidateStatus']!='market_verified' or window['status']!='available': return 'unverified'
    if stamp(window['observedAt'])>capture: return 'late'
    m=window['market']
    band=window['fifteenMinute']
    symbol=row['symbol'].upper()
    if (m['base']!=symbol or m['quote']!='USDT' or m['symbol']!=symbol+'-USDT'
        or m['exchange']!='okx' or not m['identitySource'] or stamp(m['observedAt'])>capture
        or band['symbol']!=m['symbol'] or band['exchange']!='okx' or band['quoteCurrency']!='USDT'):
        return 'mapping'
    end=stamp(band['endAt'])
    if end>capture or age(now,end)>600 or end.timestamp()%300: return 'lag'
    if len(band['bars'])!=3 or stamp(band['startAt'])!=end-timedelta(minutes=15): return 'gap'
    for i,b in enumerate(band['bars']):
        if (stamp(b['startAt'])!=end-timedelta(minutes=15-5*i)
            or stamp(b['endAt'])!=end-timedelta(minutes=10-5*i)): return 'gap'
        if (b['quoteCurrency']!='USDT' or b['source']!=band['source']
            or not all(good(b[k]) for k in ('openQuote','closeQuote','volumeQuote'))): return 'invalid_bar'
    if (band['openQuote']!=band['bars'][0]['openQuote'] or band['closeQuote']!=band['bars'][-1]['closeQuote']
        or not isclose(band['volumeQuote'],sum(b['volumeQuote'] for b in band['bars']))): return 'aggregate'
    return 'complete'

def scanner(spot,now):
    age(clock(),now)
    capture=stamp(spot['observedAt'])
    rows=spot['assets']
    if age(now,capture)>600 or sorted(r['rank'] for r in rows)!=list(range(1,1001)) or len({r['id'] for r in rows})!=1000:
        return {},{"block_snapshot":len(rows)}
    verdict={}
    for r in rows:
        try: verdict[r['id']]=screen(r,now,capture)
        except (ValueError,TypeError,KeyError,AttributeError,OverflowError): verdict[r['id']]='malformed'
    return {k:True for k,v in verdict.items() if v=='complete'},dict(Counter(verdict.values()))

def read(path):
    clock()
    return json.loads(Path(path).read_text())

if __name__=='__main__':
    spot,v12,north=map(read,sys.argv[1:4])
    attempts=read(sys.argv[4]) if len(sys.argv)>4 else []
    boot=read(sys.argv[5]) if len(sys.argv)>5 else None
    now=clock()
    result=check(spot,v12,now,attempts)
    result['northflank']=northflank(north,now)
    result['osiris']['post_boot']=recovery(now,attempts,boot)
    result['osiris']['restart_precheck']=restart(now,attempts,lock_held=None,ledger_complete=None)
    _,result['spot']['screen']=scanner(spot,now)
    print(json.dumps(result,indent=2,sort_keys=True))
