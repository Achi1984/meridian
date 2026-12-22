"""One fixed research cohort. No credentials, account state or execution clients."""
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
from math import fsum
import re
import time
import threading
from urllib.error import HTTPError
from night import DAY, IDEAS, replay
from model import compare, VARIANTS
from gates import evaluate

OUT = Path('alt-results')
EXCLUDE = set('BTC USDC RLUSD XAUT USDG PYUSD PAXG'.split())


def universe(ranks):
    if [x[0] for x in ranks] != list(range(1,101)):
        raise ValueError('rank coverage')
    counts = Counter(x[2] for x in ranks)
    for rank, ident, symbol, venue, pair, source in ranks:
        if symbol in EXCLUDE:
            reason='reference_or_pegged'
        elif (venue!='okx' or pair!=symbol+'-USDT' or source not in
              ('coingecko-okex-bulk','coingecko-okex-ticker') or
              counts[symbol]!=1 or not re.fullmatch('[A-Z0-9]+',symbol)):
            reason='no_verified_pair'
        else:
            reason='candidate'
        yield dict(rank=rank,coin=symbol,id=ident,status=reason)


def metrics(seq):
    path=peak=dd=0
    for t in seq:
        path+=t['net']
        peak=max(peak,path)
        dd=max(dd,peak-path)
    losses=-fsum(min(0,t['net']) for t in seq)
    stress=fsum(t['stress'] for t in seq)
    return dict(n=len(seq),days=len({t['time']//DAY for t in seq}),net=path,
                stress=stress,ex_best=stress-max((t['stress'] for t in seq),default=0),
                pf=(path+losses)/losses if losses else None,dd=dd)


def study(btc, bars, rates, tick, hours, coin):
    trades=compare(btc,bars,rates,tick)
    control=replay(btc,bars,rates,hours)
    expected=[(x['strategy'],x['i'],x['net'],x['stress']) for x in control]
    actual=[(x['idea'],x['i'],x['net'],x['stress']) for x in trades
            if x['variant']=='taker-fixed-raw']
    if actual!=expected:
        raise ValueError('control mismatch')
    groups=defaultdict(list)
    for t in trades:
        groups[t['idea'],t['variant'],t['window']].append(t)
    rows=[dict(coin=coin,idea=idea,variant=v,window=w,**metrics(groups[idea,v,w]))
          for idea in IDEAS for v in VARIANTS for w in ('early','late')]
    return rows,trades


def main():
    import transfer
    # Keep rate limiting local to this batch. Retry pages rather than entire symbols.
    original=transfer._get
    lock=threading.Lock()
    due=0.
    def paced(symbol, endpoint, **params):
        nonlocal due
        if endpoint=='market/history-candles':
            params['limit']=300
        for attempt in range(6):
            with lock:
                time.sleep(max(0,due-time.monotonic()))
                due=time.monotonic()+.18
            try:
                return original(symbol,endpoint,**params)
            except HTTPError as exc:
                if exc.code!=429 or attempt==5:
                    raise
                exc.close()
                with lock:
                    due=max(due,time.monotonic()+min(20,2**(attempt+1)))
            except ValueError:
                if params.get('limit')!=300:
                    raise
                params['limit']=100
        raise ValueError('no data')
    transfer._get=paced
    _load=transfer._load
    btc=json.loads(Path('archive/output/history.json').read_text())['bars']
    start=btc[0]['time']
    OUT.mkdir(exist_ok=True)
    ranks=json.loads(Path(__file__).with_name('ranks.json').read_text())
    coverage=list(universe(ranks))
    def process(item):
        coin=item['coin']
        for attempt in range(2):
            try:
                bars,rates,tick,hours=_load(coin+'-USDT-SWAP',start,start+60*DAY)
                break
            except Exception as e:
                if attempt:
                    item['status']=type(e).__name__+': '+str(e)[:75]
                    print('SKIP',coin,item['status'],flush=True)
                    return []
                time.sleep(2)
        try:
            rows,trades=study(btc,bars,rates,tick,hours,coin)
        except ValueError as e:
            if str(e) not in ('bad bar','range','time','funding'):
                raise
            item['status']=str(e)
            print('SKIP',coin,item['status'],flush=True)
            return []
        (OUT/(coin+'.json')).write_text(json.dumps(dict(bars=bars,rates=rates,tick=tick,
            trades=trades),allow_nan=False))
        item['status']='ok'
        print('MARKET',coin,len(trades),flush=True)
        return rows
    with ThreadPoolExecutor(max_workers=5) as pool:
        rows=[r for group in pool.map(process,[x for x in coverage if x['status']=='candidate']) for r in group]
    if not rows:
        raise ValueError('no eligible markets')
    gates=evaluate(rows)
    print('COVERAGE',start,Counter(x['status'] for x in coverage),len(rows))
    print('ALLOCATION',{k:v for k,v in gates.items() if k!='decisions'})
    print('WATCH',[k for k,v in gates['decisions'].items() if v['watch_only']])
    summary=[]
    for idea in IDEAS:
        for v in VARIANTS:
            result=[idea,v]
            for w in ('early','late'):
                matches=[x for x in rows if (x['idea'],x['variant'],x['window'])==(idea,v,w)]
                result.extend([sum(x['n'] for x in matches),round(fsum(x['net'] for x in matches),2),
                               round(fsum(x['stress'] for x in matches),2),sum(x['net']>0 for x in matches)])
            summary.append(result)
            print('TOTAL','|'.join(map(str,result)))
    (OUT/'results.json').write_text(json.dumps(dict(start=start,coverage=coverage,rows=rows,
                      gates=gates,summary=summary),allow_nan=False))


if __name__=='__main__':
    main()
