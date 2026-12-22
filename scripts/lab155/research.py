"""Frozen historical panels. No account or strategy modifications."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys
import time
from http.client import HTTPException
import archive
import study

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'v12'))
from transfer import _load, DAY

CUTS=(.005,.01,.015,.02)
COINS=json.loads((ROOT/'maker108/top50.json').read_text())
ERRORS=(ValueError,TypeError,KeyError,IndexError,ArithmeticError,OSError,HTTPException)


def compare(bars,rates,start,end):
    return {str(k*100):{kind:study.run(bars,rates,start,end,k,trail)
                         for kind,trail in [('fixed',False),('trail',True)]} for k in CUTS}


def year():
    bars,rates,manifest=archive.load()
    return dict(manifest=manifest, windows={str(n):compare(bars,rates,archive.END-n*DAY,archive.END)
                                            for n in (90,180,365)})


def market(coin,cutoff):
    start=cutoff-30*DAY
    first=(start-2*DAY)//DAY*DAY
    for attempt in range(2):
        try:
            bars,rates,_,step=_load(coin+'-USDT-SWAP',first,cutoff)
            raw=json.dumps([bars,rates],sort_keys=True,allow_nan=False).encode()
            return dict(results=compare(bars,rates,start,cutoff),sha256=sha256(raw).hexdigest(),
                        interval_hours=step,receipts=len(rates))
        except ERRORS as exc:
            if attempt or 'unsupported contract' in str(exc):
                return dict(error=type(exc).__name__+': '+str(exc)[:120])
            time.sleep(2)


def screen(source):
    cutoff=source['cutoff']
    if len(set(COINS))!=50 or cutoff!=1797883200000:
        raise ValueError('unexpected universe or V150 anchor')
    with ThreadPoolExecutor(4) as pool:
        rows=dict(zip(COINS,pool.map(lambda c:market(c,cutoff),COINS)))
    valid=[c for c,r in rows.items() if 'results' in r]
    if len(valid)<30 or 'ALGO' not in valid:
        raise ValueError('incomplete Top 50 '+str({c:v for c,v in rows.items() if 'error' in v})[:700])
    for key in ('0.5','1','1.5','2'):
        actual=rows['ALGO']['results'][str(float(key))]['fixed']
        original=source['history']['reversal']['ALGO/'+key]
        for field in ('net','stress','closed','open','funding','fees'):
            if abs(original[field]-actual[field])>1e-6:
                raise ValueError(f'ALGO mismatch {key} {field}')
    return dict(cutoff=cutoff,rows=rows,valid=valid)


def main():
    out=Path('result')
    out.mkdir(exist_ok=True)
    source=json.loads(Path('source/report.json').read_bytes())
    for name,fn in [('year',year),('screen',lambda:screen(source))]:
        target=out/(name+'.json')
        prior=Path('ledger')/target.name
        if prior.exists():
            target.write_bytes(prior.read_bytes())
        else:
            data=fn()
            target.write_text(json.dumps(data,sort_keys=True,ensure_ascii=False,allow_nan=False,indent=2)+'\n')
        report=json.loads(target.read_bytes())
        if name=='year':
            print('ALGO coverage',report['manifest']['bars'],report['manifest']['funding'],flush=True)
            for n,w in report['windows'].items():
                print(n,'days',[(k,round(v['fixed']['net'],2),round(v['fixed']['without3'],2)) for k,v in w.items()],flush=True)
        else:
            print('Top 50 verified',len(report['valid']),flush=True)


if __name__=='__main__':
    main()
