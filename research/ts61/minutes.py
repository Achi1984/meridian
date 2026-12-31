"""Optional fresh retrieval. Redirect stdout to a NEW file for comparison."""
import datetime as dt
import json
from concurrent.futures import ThreadPoolExecutor
import subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def read(name):
    return json.loads((ROOT/name).read_text())
def key(asset,t):
    return f'{asset}:{(t//60000+1)*60000}'
def fetch(k):
    asset,t=k.split(':')
    url=f'https://www.okx.com/api/v5/market/history-candles?instId={asset}-USDT-SWAP&bar=1m&after={int(t)+60000}&limit=3'
    try:

        data=json.loads(subprocess.check_output(["curl","-fsS","--max-time","14",url]))
        return k,next(x for x in data['data'] if x[0]==t and x[-1]=='1')
    except Exception as e:
        return k, None
def ms(t):
    return int(dt.datetime.fromisoformat(t).timestamp()*1000)
if __name__=='__main__':
    w=read('wld.json')
    keys={key('ALGO',ms(j['times'][-1])) for j in read('jobs.json')}
    keys.update(key('WLD',r[f]) for r in w['ledger'] for f in ('signal_observed_ms','exit_receipt_ms'))
    keys.add(key('WLD',w['position']['signal_observed_ms']))
    with ThreadPoolExecutor(4) as pool:
        print(json.dumps(dict(pool.map(fetch,sorted(keys))),indent=1))
