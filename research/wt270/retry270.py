"""Recheck failed hour paths using documented versioned endpoint."""
from pathlib import Path
import csv,hashlib,time,json
from urllib.request import urlopen
from urllib.error import HTTPError

def probe():
    with open('coverage.csv') as f:
        dates=[r['utc'] for r in csv.DictReader(f) if not r['sha256']]
    out={}
    for t in dates:
        url='https://api.cryptohftdata.com/v1/download?file=binance_futures/'+t[:10]+'/'+t[11:13]+'/SOLUSDT_liquidations.parquet'
        try:
            with urlopen(url,timeout=12) as res:raw=res.read(2000001)
            out[t]=[res.status,len(raw),hashlib.sha256(raw).hexdigest()]
        except HTTPError as exc:
            out[t]=[exc.code]
            if exc.code in (401,403,429):break
        except OSError as exc:out[t]=[str(exc)]
        time.sleep(1.05)
    Path('retry.json').write_text(json.dumps(out,indent=2)+'\n')

if __name__=='__main__':probe()
