"""V12.191. Passive bid opportunity probe. Only public GET requests."""
import json
from math import fsum, floor
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from maker108.feed108 import OKX


def assess(bid, ahead, size, start, prints):
    sells = [r for r in prints if r['m'] and start < r['T'] <= start+10000]
    at_bid = fsum(float(r['q']) for r in sells if float(r['p']) == bid)
    through = any(float(r['p']) < bid for r in sells)
    return dict(sold=at_bid,through=through,queue_covered=at_bid>=ahead+size)


def observe():
    api = OKX()
    samples = []
    for _ in range(6):
        for coin in ('BTC','ETH','SOL'):
            b = api.book(coin)
            bid,ahead = b['bids'][0]
            lot = api.lot(coin)
            size = floor((1000/12)/bid/lot)*lot
            samples.append(dict(coin=coin,bid=bid,ahead=ahead,ask=b['asks'][0][0],
                                size=size,minimum=api.minimum(coin),stamp=b['T'],start=b['time']))
        time.sleep(11)
    for s in samples:
        t = s['start']
        if s['size'] < s['minimum'] or t-s['stamp'] > 2000:
            s['skip'] = 'size' if s['size'] < s['minimum'] else 'stale'
            continue
        prints = api.trades(s['coin'],t+1,t+10000)
        s.update(assess(s['bid'],s['ahead'],s['size'],t,prints))
        s['prints'] = prints
    for coin in ('BTC','ETH','SOL'):
        valid = [s for s in samples if s['coin']==coin and 'skip' not in s]
        print(coin,'usable',len(valid),'through',sum(s['through'] for s in valid),
              'queue',sum(s['queue_covered'] for s in valid))
    Path('book.json').write_text(json.dumps(samples,allow_nan=False))


if __name__ == '__main__':
    observe()
