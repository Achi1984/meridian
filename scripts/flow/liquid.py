"""Public first-day Binance Futures liquidation prints only."""
import gzip,io,csv,json,urllib.request,hashlib
from pathlib import Path

def get(r):
    day=r['day'].replace('-','/')
    coin=r['coin']
    url=f'https://datasets.tardis.dev/v1/binance-futures/liquidations/{day}/{coin}.csv.gz'
    with urllib.request.urlopen(url,timeout=30) as f:
        blob=f.read()
    rows=list(csv.DictReader(io.StringIO(gzip.decompress(blob).decode())))
    if not rows or any(x['symbol']!=coin or x['exchange']!='binance-futures' for x in rows):
        raise ValueError('no valid tape')
    t=r['t']*1000000
    return dict(url=url,sha=hashlib.sha256(blob).hexdigest(),count=len(rows),
                events=[x for x in rows if t<=int(x['timestamp'])<t+900000000 and int(x['local_timestamp'])<t+900000000])

if __name__=='__main__':
    out={}
    for path in sorted(Path('.').glob('data?.json')):
        for r in json.loads(path.read_text())[1]:
            if r['day'].endswith('-01'):
                key=r['day']+r['coin']
                try:
                    out[key]=get(r)
                except Exception as e:
                    print(key,str(e)[:100])
    Path('liquid.json').write_text(json.dumps(out))
