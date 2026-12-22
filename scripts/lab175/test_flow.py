import json
import unittest
from unittest.mock import patch,MagicMock
import flow

T=1797897600000
BTC='BTC-USDT-SWAP'


class FeedTests(unittest.TestCase):
    def setUp(self):
        self.oi=dict(instId=BTC,instType='SWAP',oi='25',oiUsd='100',ts=T)
        self.book=dict(ts=T,bids=[[100-i,2] for i in range(20)],asks=[[101+i,1] for i in range(20)])
        self.prints=[dict(instId=BTC,tradeId=str(i),px=100,sz=i,ts=T,side=s)
                     for i,s in [(1,'buy'),(3,'sell')]]

    def test_depth_flow(self):
        result=flow.snapshot(BTC,self.oi,self.book,self.prints,T)
        self.assertEqual(result['buy_fraction'],.25)
        self.assertEqual(result['bid_fraction'],2/3)
        self.assertEqual(result['oi_contracts'],25)

    def test_closed_on_stale_and_duplicate(self):
        for oi,book,trades in [(dict(self.oi,ts=T-61000),self.book,self.prints),
                               (self.oi,dict(self.book,ts=T-16000),self.prints),
                               (self.oi,self.book,self.prints*2),
                               (self.oi,self.book,[dict(x,ts=T-16000) for x in self.prints])]:
            self.assertRaises(ValueError,flow.snapshot,BTC,oi,book,trades,T)

    def test_sample(self):
        ws=MagicMock()
        ack=json.dumps(dict(event='subscribe',arg=flow.ARG))
        event=dict(ts=T,sz='10',bkPx='101',side='buy')
        data=[dict(instId=c,instType='SWAP',details=[event,event,dict(event,ts=T-1)])
              for c in (BTC,'DOGE-USDT-SWAP')]
        ws.recv.side_effect=[ack,json.dumps(dict(arg=flow.ARG,data=data))]
        with patch.object(flow,'now',return_value=T),patch.object(flow.time,'monotonic',side_effect=[0,1,51]):
            sample=flow.sample(ws)
        self.assertEqual((sample['count'],sample['other_count']),(1,1))
        ws.recv.side_effect=[ack]
        self.assertEqual(flow.sample(ws,0)['status'],'empty')
        ws.recv.side_effect=['{"event":"error"}']
        self.assertRaises(ValueError,flow.sample,ws,0)

    def test_failure_is_not_zero(self):
        with patch.dict('sys.modules',{'websockets.sync.client':None}):
            sample=flow.stream()
        self.assertEqual(sample['status'],'error')
        self.assertIsNone(sample['count'])

class Independent(unittest.TestCase):
    def test_bybit(self):
        packet=dict(topic='allLiquidation.BTCUSDT',data=[dict(s='BTCUSDT',S='Buy',T=T,p='90000',v='1')])
        self.assertEqual(list(flow.bybit_rows(packet,T,T))[0]['position'],'long')
        self.assertEqual(list(flow.bybit_rows(packet,T+1,T+1)),[])
        packet['topic']='allLiquidation.ETHUSDT'
        with self.assertRaises(ValueError):
            list(flow.bybit_rows(packet,T,T))
