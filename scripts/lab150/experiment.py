"""Frozen historical selection, then independent paper accounts with no historical carry-in."""
import gzip
from http.client import HTTPException
import hashlib
import json
import math
from pathlib import Path
import sys
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'v12'))
from transfer import _load, _check
import threshold
import short
import repair

HOUR=3600000
DAY=24*HOUR
BAR=HOUR//4
REV=('ALGO','ICP','ENA','ETC','LTC')
MARKETS=('BTC','ETH','SOL')+REV
GROUPS=('reversal','short')
VERSION='V12.150'
ERRORS=(ValueError,TypeError,KeyError,IndexError,ArithmeticError,OSError,HTTPException)
MAX_MS=58*DAY


def encode(obj):
    return json.dumps(obj,sort_keys=True,allow_nan=False,separators=(',',':')).encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def series(coin,start,end,prior,loader):
    # Fetch a full UTC day of overlap, even at midnight.
    since = start if not prior else max(start,prior['end']//DAY*DAY-DAY)
    if prior and (prior['coin']!=coin or not start<prior['end']<=end):
        raise ValueError('archive identity or clock regression')
    if end-since>MAX_MS:
        raise ValueError('recovery interval too large')
    bars,rates,_,step=loader(coin+'-USDT-SWAP',since,end)
    if step not in (1,2,4,8) or set(rates)!=set(range(since,end,step*HOUR)):
        raise ValueError('funding gap')
    if any(not math.isfinite(x) or abs(x)>=1 for x in rates.values()):
        raise ValueError('invalid funding')
    if [b['time'] for b in bars]!=list(range(since,end,BAR)):
        raise ValueError('candle gap')
    if prior:
        cut=(since-start)//BAR
        existing=prior['bars']
        grid={int(k):v for k,v in prior['rates'].items()}
        if (len(existing)!=(prior['end']-start)//BAR or step!=prior['step']
            or existing[cut:]!=bars[:len(existing)-cut]
            or {k:v for k,v in grid.items() if k>=since}!=
               {k:v for k,v in rates.items() if k<prior['end']}):
            raise ValueError('published data changed')
        bars=existing[:cut]+bars
        rates={**grid,**rates}
    _check(bars)
    if coin in REV and any(b['volume']<=0 for b in bars):
        raise ValueError('zero volume in reversal panel')
    if bars[0]['time']!=start or set(rates)!=set(range(start,end,step*HOUR)):
        raise ValueError('archive incomplete')
    return dict(coin=coin,end=end,step=step,bars=bars,rates=rates)


def replay(data,start,end):
    result={k:{} for k in GROUPS}
    for c,s in data.items():
        if s['end']<end:
            continue
        for group,func in (('reversal',threshold.replay),('short',short.replay)):
            if group=='reversal' and c not in REV:
                continue
            begin=((start-5*DAY)-s['bars'][0]['time'])//BAR
            finish=(end-s['bars'][0]['time'])//BAR
            bars=s['bars'][begin:finish]
            rates={int(t):v for t,v in s['rates'].items() if start-5*DAY<=int(t)<end}
            for model,row in func(bars,rates,start,end).items():
                result[group][c+'/'+model]=row
    return result


def qualifies(row,n):
    return (row and row['closed']>=n and row['dd']<15 and
            min(row['realized'],row['net'],row['stress'])>0)


def choose(train,check):
    picks={}
    for group in GROUPS:
        eligible=sorted(k for k,r in train[group].items() if qualifies(r,5))
        candidate=max(eligible,key=lambda k:train[group][k]['stress'],default=None)
        passed=bool(candidate and qualifies(check[group].get(candidate),2))
        picks[group]=dict(candidate=candidate,eligible=len(eligible),selected=candidate if passed else None)
    return picks


def combine(picks,forward):
    held=[(g,v['selected']) for g,v in picks.items() if v['selected']]
    result=dict(initial=1000,cash_weight=1-len(held)/2,missing=[],net=None,stress=None,equity=None)
    result['missing']=[k for g,k in held if k not in forward[g]]
    if result['missing']:
        return result
    for field in ('net','realized','stress','funding','fees'):
        result[field]=math.fsum(.5*forward[g][k][field] for g,k in held)
    result['short_slippage']=math.fsum(.5*forward[g][k].get('slippage',0) for g,k in held)
    result['total_costs']=result['fees']+result['short_slippage']
    result['equity']=1000+result['net']
    return result


def selection_id(record):
    keys=('version','cutoff','launch','universe','train','check','history','picks')
    return digest(encode({k:record[k] for k in keys}))


def read_archive(path,prior):
    if not prior:
        return {}
    raw=gzip.decompress(path.read_bytes())
    if digest(raw)!=prior['archive_sha256'] or prior['version']!=VERSION:
        raise ValueError('checkpoint mismatch')
    archive=json.loads(raw)
    if set(archive)!=set(prior['universe']):
        raise ValueError('incomplete market archive')
    return archive


def run(prior,archive,now,loader=_load,clock=lambda:time.time_ns()//1000000):
    end=(now-120000)//HOUR*HOUR
    cutoff=prior['cutoff'] if prior else end
    first=(cutoff-35*DAY)//DAY*DAY
    universe=prior['universe'] if prior else MARKETS
    if prior and (prior['selection_id']!=selection_id(prior) or prior['launch']%HOUR
                  or universe!=list(MARKETS)):
        raise ValueError('frozen selection changed')
    if prior and end<prior['end']:
        raise ValueError('regressive observation')
    def update(c):
        try:
            return c,series(c,first,end,archive.get(c),loader),None
        except ERRORS as exc:
            return c,archive.get(c),type(exc).__name__+': '+str(exc)[:96]
    with ThreadPoolExecutor(3) as pool:
        updates=list(pool.map(update,universe))
    fresh={c:s for c,s,error in updates if not error}
    saved={c:s for c,s,error in updates if s}
    gaps={c:err for c,s,err in updates if err}
    if not prior:
        if not {'BTC','ETH','SOL'}<=fresh.keys() or not set(REV)<=fresh.keys():
            raise ValueError('incomplete starting universe '+str(gaps))
        train=replay(fresh,cutoff-30*DAY,cutoff-9*DAY)
        check=replay(fresh,cutoff-9*DAY,cutoff)
        results=replay(fresh,cutoff-30*DAY,cutoff)
        picks=choose(train,check)
        launch=(max(now,clock())//HOUR+1)*HOUR
    else:
        train,check,results,picks,launch=(prior[k] for k in ('train','check','history','picks','launch'))
        if picks!=choose(train,check) or launch<=cutoff:
            raise ValueError('selection changed')
    forward=replay(fresh,launch,end) if end>launch else {g:{} for g in GROUPS}
    if end<=launch:
        combo=dict(initial=1000,equity=1000,net=0,stress=0,missing=[],cash_weight=1)
    else:
        combo=combine(picks,forward)
    record=dict(version=VERSION,cutoff=cutoff,launch=launch,end=end,universe=list(universe),
                gaps=gaps,train=train,check=check,history=results,picks=picks,forward=forward,
                portfolio=combo,observed=now,archive_sha256=digest(encode(saved)))
    record['selection_id']=selection_id(record)
    return record,saved


def main():
    from display import render
    folder=Path('ledger')
    prior=json.loads((folder/'report.json').read_bytes()) if (folder/'report.json').exists() else None
    if bool(prior)!=(folder/'candles.json.gz').exists():
        raise ValueError('incomplete checkpoint')
    archive=read_archive(folder/'candles.json.gz',prior)
    if prior and (folder/'selection.txt').read_text().strip()!=prior['selection_id']:
        raise ValueError('selection receipt mismatch')
    now=time.time_ns()//1000000
    data,saved=run(prior,archive,now)
    receipt=json.loads(Path('btc.json').read_bytes())
    try:
        data['repair']=repair.analyze(receipt,time.time_ns()//1000000,(prior or {}).get('repair'))
    except ERRORS as exc:
        data['repair']=None
        data['repair_error']=type(exc).__name__
    out=Path('result')
    out.mkdir(exist_ok=True)
    (out/'selection.txt').write_text(data['selection_id']+'\n')
    (out/'candles.json.gz').write_bytes(gzip.compress(encode(saved),mtime=0))
    (out/'report.json').write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)+'\n')
    (out/'Dashboard.md').write_text(render(data))
    print(VERSION,'markets',len(saved),'gaps',list(data['gaps']),'picks',data['picks'])
    print('BTC funding review',bool(data.get('repair')))


if __name__=='__main__':
    main()
