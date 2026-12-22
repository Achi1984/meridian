"""One prospective cohort. A run replays the full prefix, never adds daily totals."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import json
import hashlib
import threading
import time
from urllib.error import HTTPError
from pairs import START,END,DAY,BAR,HERE,replay,summary,validate


def check_rules():
    for path, expected in json.loads((HERE/'fixed.json').read_text()).items():
        if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=expected:
            raise ValueError('frozen code changed: '+path)


def bounds(now):
    # Use completed bars only, with two minutes of publication slack.
    first=START//DAY*DAY-DAY
    stop=min(END, (now-120000)//BAR*BAR)
    return first,stop


def run():
    check_rules()
    first,stop=bounds(int(time.time()*1000))
    coins=json.loads((HERE/'coins.json').read_text())
    out=Path('prospective')
    out.mkdir(exist_ok=True)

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

    btc=_load('BTC-USDT-SWAP',first,stop)[0]
    validate(btc,first)
    if len(btc)*BAR!=stop-first:
        raise ValueError('cutoff')
    (out/'btc.json').write_text(json.dumps(btc,allow_nan=False))
    def process(coin):
        for attempt in range(2):
            try:
                bars,rates,_,_=_load(coin+'-USDT-SWAP',first,stop)
                rows=replay(btc,bars,rates,(START-first)//BAR)
                break
            except (OSError,ValueError) as e:
                if attempt:
                    return coin,None,type(e).__name__+' '+str(e)[:90]
                time.sleep(2)
        for t in rows:
            t['coin']=coin
        (out/(coin+'.json')).write_text(json.dumps(dict(bars=bars,rates=rates,
                   rows=rows),allow_nan=False))
        return coin,rows,None
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(process,coins))
    missing={coin:reason for coin,rows,reason in results if rows is None}
    trades=[r for _,rows,_ in results if rows for r in rows]
    state='incomplete' if missing else ('closed' if stop==END else
          'warmup' if stop<START+7*BAR else 'observing')
    report=dict(start=START,end=END,cutoff=stop,state=state,missing=missing,
                covered=len(coins)-len(missing),signals=len(trades)//6,
                summary=summary(trades) if not missing else [],live=False)
    (out/'report.json').write_text(json.dumps(report,allow_nan=False))
    print('V1247',state,datetime.fromtimestamp(stop/1000,timezone.utc).isoformat(),
          report['covered'],report['signals'],missing)
    for r in report['summary']:
        print('PAIR',r['idea'],r['reverse'],r['minutes'],r['n'],round(r['net'],2),
              round(r['stress'],2),r['loss'],r['reasons'].get('gave_back',0))
    if missing:
        raise SystemExit('Incomplete source coverage. No ranking.')


if __name__=='__main__':
    run()
