"""No database access. Run from staging directory with Python dependencies installed."""
import asyncio,json,unittest
from datetime import datetime
from unittest.mock import patch
from main import app,observe,clock,Q,M,pack
from paper import start,tick

class Checks(unittest.IsolatedAsyncioTestCase):
    async def call(self,headers):
        out=[]
        async def send(ev):out.append(ev)
        async def read():return dict(type='http.request',body=json.dumps(dict(version=1,invocation_id="sample",trigger=dict(type="schedule",id="sample",name="algo-quarter"),data=dict(scheduled_at=datetime.now().astimezone().isoformat()))).encode())
        await app(dict(type='http',path='/observe',method='POST',headers=headers),read,send)
        return out[0]['status']
    async def test_source(self):
        with patch('main.observe') as f:
            self.assertEqual(await self.call([]),401)
            f.assert_not_called()
            self.assertEqual(await self.call([(b'x-neon-trigger-invocation-id',b'sample')]),204)
            f.assert_called_once()
    def test_write(self):
        t=1798313400000
        def snapshot(t):
            return dict(now=t+10000,t=t,signal=False,quote_ms=t+9990,bid=.107,ask=.108,
                        ct_val=10,errors=[],oi={t-5*M:100},spread_bps=93)
        src=pack(tick(start(t-Q),snapshot(t-Q)))
        for active in (False,True):
            row=dict(version=1,active=active,ledger=src)
            with patch('main.sql',side_effect=[[row],[dict(version=2)]]) as sql,patch('main.snapshot',return_value=snapshot(t)):
                observe()
                self.assertEqual(sql.call_args_list[-1].args[1]==src,not active)
            if active:
                with patch('main.sql',side_effect=[[row],[]]),patch('main.snapshot',return_value=snapshot(t)):
                    with self.assertRaises(ValueError):observe()
