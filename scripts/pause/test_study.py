from unittest import TestCase
from study import window,interest,signal,weekday,weekend,NY
from datetime import datetime

class Session(TestCase):
    def test_middle_of_break(self):
        bars={60*i:1 for i in [-1,*range(60,137)]}
        bars[59*60]=1
        self.assertEqual(window(bars,0),"no pause")

    def test_partial(self):
        bars={60*i:1 for i in [-1,*range(60,137)]}
        self.assertEqual(window(bars,0),'ok')
        bars[30*60]=1
        self.assertEqual(window(bars,0),'no pause')
        del bars[30*60],bars[91*60]
        self.assertEqual(window(bars,0),'incomplete')

    def test_oi(self):
        self.assertIsNone(interest([(1,2),(2700,3)],0))
        self.assertIsNone(interest([(-1801,2),(2700,3)],0))
        self.assertEqual(interest([(0,2),(2700,3)],0),.5)

    def test_entry(self):
        t=int(datetime(2025,2,3,17,tzinfo=NY).timestamp())
        bars={t+60*i:(i,i+1) for i in [-1,*range(60,137)]}
        crypto={s:{str(t):[[[1,2,3]]*3,[None,None]]} for s in ('BTCUSDT','ETHUSDT')}
        r=weekday({'NQ':bars},crypto)[0][0]
        self.assertEqual((r['move'],r['entry'],r['exit']),(2500,76,136))
        crypto['ETHUSDT'][str(t)][0][1]=None
        self.assertIsNone(signal(crypto,t))

    def test_sunday(self):
        ts=lambda d,h,m:int(datetime(2025,1,d,h,m,tzinfo=NY).timestamp())
        bars={ts(3,16,59):(1,100),ts(5,18,0):(101,70),ts(5,19,0):(102,64),
              ts(5,22,59):(999,103)}
        r=weekend({'NQ':bars})[0][0]
        self.assertAlmostEqual(r['gap'],100)
        self.assertEqual((r['entry'],r['exit']),(102,103))
