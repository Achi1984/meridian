"""BTC97-100. Bounded public observation, no trading or credentials."""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import time

URL = 'wss://fstream.binance.com/market/stream'
STREAM = 'btcusdt@forceOrder'


def now():
    return time.time_ns() // 1_000_000


def snapshot(event, received, seen):
    """Deduplicate identical exchange payloads within one short session."""
    if event.get('stream', STREAM) != STREAM:
        raise ValueError('stream')
    data = event.get('data', event)
    o = data['o']
    if (data['e'] != 'forceOrder' or o['s'] != 'BTCUSDT'
            or o['S'] not in ('SELL','BUY') or str(o.get('st',1)) != '1'):
        raise ValueError('wrong event')
    if any(type(x) != int or x <= 0 for x in (o['T'],data['E'],received)):
        raise ValueError('timestamp')
    qty, price = Decimal(o['z']), Decimal(o['ap'])
    if any(not x.is_finite() or x <= 0 for x in (qty,price)):
        raise ValueError('missing execution')
    key = json.dumps(data, sort_keys=True)
    if key in seen:
        return None
    seen.add(key)
    return dict(kind='snapshot', received_ms=received, exchange_ms=data['E'],
                trade_ms=o['T'], side=o['S'], snapshot_usdt=str(qty*price),
                raw=data)


def observe(out, seconds, connect):
    if not 1 <= seconds <= 900:
        raise ValueError('1 to 900 seconds')
    def emit(**fields):
        print(json.dumps(fields, allow_nan=False),file=out,flush=True)
    emit(kind='attempt', received_ms=now(), stream=STREAM, requested_s=seconds)
    seen=set()
    duplicates=0
    last_ok=None
    try:
        with connect(URL, open_timeout=15, close_timeout=2, ping_interval=10,
                     ping_timeout=5) as ws:
            ws.send(json.dumps(dict(method='SUBSCRIBE',params=[STREAM],id=1)))
            ack=json.loads(ws.recv(timeout=5))
            if ack.get('id') != 1 or 'result' not in ack or ack['result'] is not None:
                raise ValueError('not acknowledged')
            last_ok=now()
            emit(kind='subscribed',received_ms=last_ok)
            deadline=time.monotonic()+seconds
            while True:
                left=deadline-time.monotonic()
                if left<=0:
                    break
                try:
                    msg=ws.recv(timeout=left)
                except TimeoutError:
                    break
                received=now()
                if received < last_ok:
                    raise ValueError('clock')
                row=snapshot(json.loads(msg),received,seen)
                if row:
                    emit(**row)
                else:
                    duplicates+=1
                last_ok=received
            if not ws.ping().wait(3):
                raise TimeoutError('no pong')
            emit(kind='end', received_ms=now(), snapshots=len(seen),
                 duplicates=duplicates,coverage='sampled_only', total_usdt=None)
            return True
    except Exception as exc:
        emit(kind='gap',received_ms=now(),last_ok_ms=last_ok,
             error=type(exc).__name__, detail=str(exc)[:150],total_usdt=None)
        return False


if __name__=='__main__':
    from websockets.sync.client import connect
    p=argparse.ArgumentParser()
    p.add_argument('output',type=Path)
    p.add_argument('--seconds',type=int,default=30)
    args=p.parse_args()
    with args.output.open('x') as out:
        if not observe(out,args.seconds,connect):
            raise SystemExit(1)
