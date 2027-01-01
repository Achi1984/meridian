"""Public historical USD-M archives for #2298."""
import csv
import io
import json
import math
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone


def fetch(path):
    for attempt in range(4):
        try:
            url = 'https://data.binance.vision/data/futures/um/daily/' + path
            with urllib.request.urlopen(url,timeout=30) as f:
                archive = zipfile.ZipFile(io.BytesIO(f.read()))
                return archive.read(archive.namelist()[0]).decode('utf-8-sig')
        except Exception as exc:
            if getattr(exc,'code',0)==404 and path.startswith('metrics/'):
                return ''
            if attempt==3:
                raise
            time.sleep(2**attempt)


def window(r):
    day, coin, t = r['day'], r['coin'], int(r['time'])
    raw = fetch(f'klines/{coin}/1m/{coin}-1m-{day}.zip')
    bars = {}
    for line in csv.reader(raw.splitlines()):
        if not line or not line[0].isdigit():
            continue
        stamp = int(line[0])
        if (stamp-1000*t)%60000:
            continue
        m = (stamp-1000*t)//60000
        if -65<=m<=240:
            assert m not in bars
            o,h,l,c,v = map(float,line[1:6])
            assert 0<l<=min(o,c)<=max(o,c)<=h and math.isfinite(h)
            assert math.isfinite(v) and v>0
            bars[m] = [o,h,l,c,v]
    for m,key in zip((0,15,60,240),('entry','p15','p60','p240')):
        assert bars[m][0]==float(r[key])
    raw = fetch(f'metrics/{coin}/{coin}-metrics-{day}.zip')
    oi = {}
    for line in csv.DictReader(raw.splitlines()):
        stamp = int(datetime.fromisoformat(line['create_time']).replace(tzinfo=timezone.utc).timestamp())
        if t-1200<=stamp<t+14400 and stamp%300==0:
            value = float(line['sum_open_interest'] or 'nan')
            assert stamp not in oi
            if math.isfinite(value) and value>0:
                oi[stamp] = value
    return json.dumps([day,coin,[bars[m] for m in range(-65,241)],oi],separators=(',',':'))


if __name__=='__main__':
    with open('entries.csv') as f:
        rows = {(r['day'],r['coin']):r for r in csv.DictReader(f)}
    with ThreadPoolExecutor(5) as pool, open('data.jsonl','w') as f:
        for line in pool.map(window,rows.values()):
            print(line,file=f)
