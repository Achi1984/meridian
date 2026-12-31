"""Entry price source check, runs only on explicit request."""
from minutes import fetch,read
from concurrent.futures import ThreadPoolExecutor
import json
if __name__=='__main__':
    keys={f"ALGO:{r['at']}" for rows in read('../ts51/data/events.json').values() for r in rows}
    keys.update(f"WLD:{r['entry_ms']}" for r in read('wld.json')['ledger'])
    with ThreadPoolExecutor(4) as pool:
        print(json.dumps(dict(pool.map(fetch,sorted(keys))),indent=1))
