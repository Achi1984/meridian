import time,json,datetime
from scanner import _page,_get,_ms,_observe,HOUR,STEP
from concurrent.futures import ThreadPoolExecutor
q=json.load(open('queue.json'))
now=int(time.time()*1000)
end=now//STEP*STEP
pairs={}; ids={}; good=set()
for j in [4,2]:
    for row in _page(j):
        if row.get('target')!='USDT' or row.get('target_coin_id')!='tether' or (row.get('market') or {}).get('identifier')!='okex':continue
        c,s=row.get('coin_id'),row.get('base')
        pairs.setdefault(s,set()).add(c)
        ids.setdefault(c,set()).add(s)
        if row.get('is_stale') is False and row.get('is_anomaly') is False and 0<=now-_ms(row.get('last_fetch_at'))<=2*HOUR:good.add((c,s))
    time.sleep(2)
live={r['instId'] for r in _get('public/instruments',instType='SPOT') if r['state']=='live'}
def check(r):
    c=r['id']; p=r['check_pair']; s=p[:-5]
    if (c,s) not in good or pairs.get(s)!={c} or ids.get(c)!={s}:return 'identity_pending'
    if p not in live:return 'instrument_pending'
    try:
        v=_observe(dict(rank=r['rank'],intervals=dict(market=dict(symbol=p))),end)
        if len(v['bars5m'])==12 and all(z[5]>0 for z in v['bars5m']):return 'complete'
        return 'volume_gap'
    except Exception as e:return 'window_'+type(e).__name__
with ThreadPoolExecutor(3) as pool:
    results=list(pool.map(check,q))
from collections import Counter
print('RECHECK',datetime.datetime.fromtimestamp(end/1000,datetime.timezone.utc),dict(Counter(results)))
