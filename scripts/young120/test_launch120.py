from unittest import TestCase
from unittest.mock import patch
import launch120 as l
from engine120 import initial

class Launch(TestCase):
    def setUp(self):
        mocked=patch.object(l,'sentiment',side_effect=OSError)
        self.addCleanup(mocked.stop)
        mocked.start()

    def test_age(self):
        self.assertEqual(l.candidates(1796083200000,{'A':[0,0,'2025-12-01'],'B':[0,0,'2025-12-02']}),['B'])

    def test_missing_month(self):
        t=1796083200000
        class Feed:
            def now(self): return t+32000
            def instruments(self): return {'BTC':'BTC-USDT-SWAP'}
            def bars(self,c,end,count):
                return [dict(time=end-i*l.BAR,high=1,low=1,open=1,close=1,volume=1,quote=1)
                        for i in range(count,0,-1)]
        with patch.object(l,'snapshot',side_effect=OSError):
            for variant in ('fixed','adaptive'):
                s,e=l.observe(initial(t,variant),Feed())
                self.assertEqual((s['eligible'],s['orders'],s['equity']),([],0,1000))
                self.assertIn('CMC fehlt',l.board(s))

    def test_long_outage(self):
        from test_engine120 import Feed,START,bars
        class Recovery(Feed):
            def instruments(self): return {'A':'A','BTC':'BTC'}
            def now(self): return START+301*l.BAR+30000
            def bars(self,c,end,count):
                if count>300: raise ValueError('API limit')
                return bars(end)['A']
        f=Recovery()
        f.ticks=[dict(a=1,T=START+35000,m=False,p=100.10,q=9)]
        s,_=l.advance(initial(START,'fixed'),START,bars(START,True),f,['A'])
        with patch.object(l,'snapshot',side_effect=OSError):
            s,e=l.observe(s,f)
        self.assertEqual((s['missed'],s['closed'],s['orders']),(300,1,1))
        self.assertEqual([x['at'] for x in e if x['action']=='exit'],[START+l.HOLD])
        self.assertEqual(s['observed_until'],START+301*l.BAR)

class Sentiment(TestCase):
    def test_external_day(self):
        from io import BytesIO
        for offset,score,expected in [(1,13,{}),(-86400,13,{}),(0,101,{}),(0,14,dict(value=14,day=1796083200000))]:
            payload=l.json.dumps(dict(data=[dict(timestamp=1796083200+offset,value=score)])).encode()
            with patch.object(l,'urlopen',return_value=BytesIO(payload)):
                self.assertEqual(l.sentiment(1796083200000),expected)
