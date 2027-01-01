import io
import json
import unittest
from unittest.mock import MagicMock
from liquidations import STREAM, observe, snapshot


def event(**change):
    o=dict(s='BTCUSDT',S='SELL',T=1001,z='0.5',ap='123.45',q='3')
    o.update(change)
    return dict(stream=STREAM,data=dict(e='forceOrder',E=1002,o=o))


class Tests(unittest.TestCase):
    def test_partial_fill(self):
        x=snapshot(event(),1020,set())
        self.assertEqual(x['snapshot_usdt'],'61.725')
        self.assertEqual([x[k] for k in ('received_ms','exchange_ms','trade_ms')],[1020,1002,1001])

    def test_dedup(self):
        seen=set()
        self.assertIsNotNone(snapshot(event(),1200,seen))
        self.assertIsNone(snapshot(event(),1250,seen))
        self.assertIsNotNone(snapshot(event(S='BUY'),1300,seen))

    def test_reject(self):
        for x in [event(st=2),event(s='ETHUSDT'),event(z='0'),event(ap='NaN'),event(T=0)]:
            with self.assertRaises(ValueError):
                snapshot(x,1020,set())

    def session(self,items):
        connect=MagicMock()
        ws=connect.return_value.__enter__.return_value
        ws.recv.side_effect=items
        ws.ping.return_value.wait.return_value=True
        out=io.StringIO()
        status=observe(out,5,connect)
        return status,[json.loads(line) for line in out.getvalue().splitlines()]

    def test_empty(self):
        ok,rows=self.session(['{"id":1,"result":null}',TimeoutError()])
        self.assertTrue(ok)
        self.assertEqual(rows[-1]['snapshots'],0)
        self.assertIsNone(rows[-1]['total_usdt'])

    def test_failure_after_snapshot(self):
        ok,rows=self.session(['{"id":1,"result":null}',json.dumps(event()),OSError()])
        self.assertFalse(ok)
        self.assertEqual([r['kind'] for r in rows],['attempt','subscribed','snapshot','gap'])

    def test_ack(self):
        ok,rows=self.session(['{"id":1}'])
        self.assertFalse(ok)
        self.assertIsNone(rows[-1]['last_ok_ms'])
