"""Reproduce the historic Binance ALGOUSDT panel from pinned public files.
Usage: python mq_extract.py local_public_archive_directory output_file.json
See mq_binance_sources.md and mq_binance_manifest.json for input provenance.
"""
from datetime import datetime
from decimal import Decimal as D
import csv, hashlib, io, json, math, sys, zipfile
from pathlib import Path
from zoneinfo import ZoneInfo
START, END, STEP = 1764374400000,1797811200000,900000
MANIFEST = Path(__file__).with_name('mq_binance_manifest.json')

def gate():
    if datetime.now(ZoneInfo('Europe/Vienna')).year>=2027:
        raise ValueError('holdout locked')

def rows(payload):
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        name, = z.namelist()
        for row in csv.reader(io.StringIO(z.read(name).decode())):
            if row and row[0].isdigit():
                yield row

def run(folder, dest):
    gate()
    bars, rates = {}, {}
    manifest=MANIFEST.read_bytes()
    if hashlib.sha256(manifest).hexdigest()!='836c72cfec7cf9b52b0a56a21e5b413413ce3827c2f43a6892bf650e34cb42cd':
        raise ValueError('input catalogue')
    sources=json.loads(manifest)
    for uri, digest in sources.items():
        gate()
        name=uri.rsplit('/',1)[1]
        payload=(folder/name).read_bytes()
        if hashlib.sha256(payload).hexdigest()!=digest:
            raise ValueError('changed file '+name)
        if '15m' in name:
            for row in rows(payload):
                t=int(row[0])
                if t<START:
                    continue
                o,h,l,c,v=map(float,row[1:6])
                if not (t<END and t not in bars and t%STEP==0 and int(row[6])==t+STEP-1
                        and 0<l<=min(o,c)<=max(o,c)<=h and v>0
                        and all(map(math.isfinite,(o,h,l,c,v)))):
                    raise ValueError(('candle',t))
                if not D(row[3])*D(row[5])-D('0.0001') <= D(row[7]) <= D(row[2])*D(row[5])+D('0.0001'):
                    raise ValueError(('base and quote volume',t))
                bars[t]=dict(time=t,open=o,high=h,low=l,close=c,volume=v)
        else:
            if name.startswith('fundingRate?'):
                batch=json.loads(payload)
                if any(r['symbol']!='ALGOUSDT' or r.get('rateType','Regular')!='Regular' for r in batch):
                    raise ValueError('market')
                entries=((r['fundingTime'],8,r['fundingRate']) for r in batch)
            else:
                entries=rows(payload)
            for raw,interval,value in entries:
                raw=int(raw)
                t=round(raw/3600000)*3600000
                if t<START:
                    continue
                if not (abs(t-raw)<=60000 and t<END and t not in rates and float(interval)==8 and abs(float(value))<1):
                    raise ValueError(('funding',raw))
                rates[t]=float(value)
    if sorted(bars)!=list(range(START,END,STEP)) or sorted(rates)!=list(range(START,END,32*STEP)):
        raise ValueError(('gap',len(bars),len(rates)))
    panel=dict(bars=[bars[k] for k in sorted(bars)],rates={k:rates[k] for k in sorted(rates)})
    raw=json.dumps(panel,separators=(',',':'),allow_nan=False).encode()
    if hashlib.sha256(raw).hexdigest()!='fdb7f746f21e7f0fea9770a8f28098bc38167004f0aaedd0f4f5c9ed68049318':
        raise ValueError('unexpected normalized file')
    with dest.open('xb') as f:
        f.write(raw)
    print(len(bars),len(rates),hashlib.sha256(raw).hexdigest())

if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]))
