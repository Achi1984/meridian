"""M19.206. Only completed Binance spot four-hour bars at each UTC midnight."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import csv
import io
import json
import math
import subprocess
import zipfile

from history import guard
import panel205 as p

DAY=6*p.BLOCK
SYMBOLS=(*p.SYMBOLS,'ALGO')


def archive(root,date,daily=False):
    guard(p.END)
    if date not in (p.PATCHES if daily else p.MONTHS):
        raise ValueError('outside panel')
    step,period=('4h','daily') if daily else ('15m','monthly')
    name=f'ALGOUSDT-{step}-{date}.zip'
    for folder in ('m193/cache','m194/cache','m19210'):
        path=Path(root)/folder/('spot-'+name)
        if path.is_file() and path.with_suffix('.zip.CHECKSUM').is_file():
            break
    return path,f'https://data.binance.vision/data/spot/{period}/klines/ALGOUSDT/{step}/{name}'


def acquire(root=Path('/tmp')):
    guard(p.END)
    (Path(root)/'m19210').mkdir(parents=True,exist_ok=True)
    sources=[archive(root,m) for m in p.MONTHS]+[archive(root,d,True) for d in p.PATCHES]
    def get(job):
        path,url=job
        guard(p.END)
        if not path.exists():
            data=subprocess.run(['curl','-fsSL','--retry','2','--max-time','25',url],
                                capture_output=True,check=True)
            path.write_bytes(data.stdout)
    jobs=[(path.with_name(path.name+ext),url+ext) for path,url in sources for ext in ('','.CHECKSUM')]
    with ThreadPoolExecutor(12) as pool:
        list(pool.map(get,jobs))
    for f,_ in sources:
        p.checked(f)
    return len(sources)


def _rows(path):
    with zipfile.ZipFile(io.BytesIO(p.checked(path))) as z:
        fn,=z.namelist()
        with z.open(fn) as raw:
            for row in csv.reader(io.TextIOWrapper(raw,encoding='utf-8-sig')):
                if row[0]!='open_time':
                    yield row


def algo(root):
    data={}
    for month in p.MONTHS:
        for row in _rows(archive(root,month)[0]):
            t,b=p._parse(row)
            if t in data:
                raise ValueError('duplicate ALGO candle')
            data[t]=b
    bars,_=p.aggregate(data)
    for day,slots in p.PATCHES.items():
        replacements={}
        for row in _rows(archive(root,day,True)[0]):
            t=int(row[0])
            guard(t+p.BLOCK)
            if t not in slots:
                continue
            o,h,l,c,v=map(float,row[1:6])
            if (t in replacements or int(row[6])!=t+p.BLOCK-1 or
                not 0<l<=min(o,c)<=max(o,c)<=h<math.inf or not 0<v<math.inf):
                raise ValueError('invalid official ALGO supplement')
            replacements[t]=(o,h,l,c)
        if set(replacements)!=set(slots):
            raise ValueError('missing ALGO supplement')
        bars.update(replacements)
    return dict(sorted(bars.items()))


def ratios(rows):
    out=[]
    prev=None
    for o,h,l,c in rows:
        if not 0<l<=min(o,c)<=max(o,c)<=h<math.inf:
            raise ValueError('invalid OHLC')
        if prev is None:
            atr=h-l
        else:
            atr=(13*atr+(max(prev,h)-min(prev,l)))/14
        out.append(atr/c)
        prev=c
    return out


def build(root,check=None):
    guard(p.END)
    result={t:dict(b=False,v=False,sigma={}) for t in range(p.START+DAY,p.END,DAY)}
    for symbol in SYMBOLS:
        bars=algo(root) if symbol=='ALGO' else p.build(root,symbol)[0]
        if list(bars)!=list(range(p.START,p.END,p.BLOCK)):
            raise ValueError('incomplete 4h history '+symbol)
        rows=list(bars.values())
        raw=ratios(rows)
        if check is not None:
            check(symbol,rows,raw)
        # The ledger divides its fixed 2% risk budget by sigma.
        for t,row in result.items():
            row['sigma'][symbol]=2*raw[(t-p.START)//p.BLOCK-1]
    return result


if __name__=='__main__':
    root=Path('/tmp')
    acquire(root)
    result=build(root)
    with (root/'vol210.json').open('w') as stream:
        json.dump(result,stream,allow_nan=False)
    print(len(result),min(result),max(result))
