"""Public OKX read-only stream. No credentials or private endpoints."""
import json
import time
from websockets.sync.client import connect

PAIRS = ('ALGO-USDT', 'BTC-USDT')


def now():
    return time.time_ns() // 1_000_000


def messages():
    with connect('wss://ws.okx.com/ws/v5/public', open_timeout=10,
                 close_timeout=2, ping_interval=20) as ws:
        ws.send(json.dumps(dict(op='subscribe', args=[
            dict(channel=c, instId=s) for s in PAIRS for c in ('books', 'trades')])))
        while True:
            msg = ws.recv(timeout=10)
            received = now()
            event = json.loads(msg)
            if event.get('event') == 'subscribe':
                continue
            if 'data' not in event:
                raise ValueError('subscription interrupted')
            yield received, event
