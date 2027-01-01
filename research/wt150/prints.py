"""WT126–135. Individual Binance USD-M trades, never aggregate trades."""
import csv
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
from http.client import HTTPException
from io import BytesIO, TextIOWrapper
import json
from math import isfinite
from pathlib import Path
import time
from urllib.request import Request, urlopen
from zipfile import ZipFile, BadZipFile

START = int(datetime(2021, 12, 30, tzinfo=timezone.utc).timestamp()*1000)
BAR = 900_000
BASE = 'https://data.binance.vision/data/futures/um/daily/trades/ALGOUSDT'


def _read(url):
    cap = 4096 if url.endswith('.CHECKSUM') else 256_000_000
    for attempt in range(3):
        try:
            request = Request(url, headers={'User-Agent':'Meridian-Archive/1.0'})
            with urlopen(request, timeout=60) as resp:
                body = resp.read(cap+1)
            if not 0 < len(body) <= cap:
                raise ValueError('invalid length')
            return body
        except (OSError, HTTPException) as exc:
            if attempt == 2 or getattr(exc, 'code', None) == 404:
                raise
            time.sleep(2**attempt)


def _parse(rows, day, wanted):
    out = {j:[] for j in wanted}
    last = -1
    for i, row in enumerate(rows):
        if i == 0 and str(row[0]).lower() == 'id':
            if row[1].lower() != 'price' or row[4].lower() != 'time' or row[5].lower().replace('_','') != 'isbuyermaker':
                raise ValueError('unexpected USD-M trades columns')
            continue
        ts = int(row[4])
        if ts >= 10**15:
            ts //= 1000
        j, elapsed = divmod(ts-START, BAR)
        if j//96 != day or ts < last:
            raise ValueError(f'wrong date or nonmonotone time {ts}')
        last = ts
        if j not in out:
            continue
        price = float(row[1])
        size = float(row[2])
        maker = row[5].lower()
        if maker not in ('true','false') or not (isfinite(price) and isfinite(size) and min(price,size)>0):
            raise ValueError(f'invalid trade {row[0]}')
        out[j].append((elapsed,price,maker=='true'))
    return out


def _load(task):
    day, wanted = task
    date = datetime.fromtimestamp((START+day*96*BAR)/1000, timezone.utc).date()
    url = f'{BASE}/ALGOUSDT-trades-{date}.zip'
    try:
        expected = _read(url+'.CHECKSUM').decode().split()[0].lower()
        raw = _read(url)
        digest = sha256(raw).hexdigest()
        if digest != expected:
            raise ValueError('SHA-256 mismatch')
        with ZipFile(BytesIO(raw)) as z:
            members = z.infolist()
            if len(members)!=1 or not members[0].filename.endswith('.csv') or members[0].file_size>1_500_000_000:
                raise ValueError('unexpected ZIP member')
            with z.open(members[0]) as src:
                values = _parse(csv.reader(TextIOWrapper(src,encoding='utf-8-sig',newline='')), day, wanted)
        return url,digest,values,None
    except (OSError, HTTPException, ValueError, IndexError, BadZipFile, csv.Error, RuntimeError) as exc:
        return url,None,{},str(exc)


def get(indices):
    """Return {bar: [(offset_ms, price, buyer_is_maker), ...]}. Unverified bars are absent."""
    days = {}
    for j in sorted(set(indices)):
        days.setdefault(j//96, []).append(j)
    frozen = Path(__file__).resolve().parents[1]/'wt120'/'inputs.json'
    expected = {r[1]:tuple(r[12:15]) for r in json.loads(frozen.read_text())
                if r[0]=='ALGO' and r[9] and r[10]}
    out, sources, failed = {}, {}, {}
    with ThreadPoolExecutor(4) as pool:
        for url,digest,values,error in pool.map(_load, days.items()):
            if error is not None:
                failed[url]=error
                print('PRINT150 excluded',url,error,flush=True)
                continue
            sources[url]=digest
            for j,seq in values.items():
                quotes = [x[1] for x in seq]
                observed = (quotes[0],max(quotes),min(quotes)) if quotes else None
                if not quotes or j in expected and observed != expected[j]:
                    reason=f'open/high/low {observed} vs {expected.get(j)}'
                    failed[f'{url}#{j}']=reason
                    print('PRINT150 excluded bar',j,reason,flush=True)
                    continue
                out[j]=seq
    counts={j:len(seq) for j,seq in out.items()}
    Path('sources_tape.json').write_text(json.dumps(dict(sources=sources,excluded=failed,
        requested=sorted(j for group in days.values() for j in group),counts=counts),sort_keys=True,indent=2)+'\n')
    print('PRINT150 days',len(sources),'of',len(days),'bars',len(out),'prints',sum(counts.values()),flush=True)
    return out
