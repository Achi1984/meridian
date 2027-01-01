import unittest
import numpy as np
import pandas as pd
from transfer30 import regime,slots,ledger,kelly,evaluate


class Checks(unittest.TestCase):
    def test_strict(self):
        x=pd.Series([10.]*21+[11,11,10,9,10],index=pd.date_range('2023-11-11',periods=26))
        self.assertEqual(regime(x,'2023-12').tolist(),[0,1,1,1,-1,-1])

    def test_slots(self):
        t=pd.date_range('2024-01-01',freq='15min',periods=160)
        q=pd.DataFrame(dict(open=100,high=101,close=100,volume=100),index=t)
        for i in [98,100,106,114]:
            q.loc[t[i-1],['high','close','volume']]=[102,99,500]
        self.assertEqual(list(slots(q,t[97],120)),list(t[[98,106,114]]))
        self.assertEqual(list(slots(q,t[97],240)),list(t[[98,114]]))

    def test_alignment(self):
        ts=pd.date_range('2024-01-01',freq='15min',periods=20)
        flags=pd.Series([-1,1],index=pd.date_range('2023-12-31',periods=2))
        prices=pd.Series(100.,index=ts)
        rates=pd.Series([.01,.001],index=ts[[0,8]])
        minute=pd.Series(100.,index=pd.date_range(ts[0],ts[-1],freq='min'))
        minute.loc[ts[0]+pd.Timedelta(minutes=1)]=99
        d=ledger(ts[:2],flags,120,prices,rates,minute)
        self.assertEqual(list(d.state),[-1,1])
        self.assertAlmostEqual(d.r0_7.iloc[0],-.0024)
        self.assertAlmostEqual(d.r1_7.iloc[0],(.9-199*.0007)/99)

    def test_sizing(self):
        for hold in [120,240]:
            t=pd.date_range('2024-01-01',periods=33,freq=f'{hold}min').to_numpy()
            w,n=kelly(t,np.ones(33)*.01,hold)
            self.assertEqual((n,w[30]),(2,0))
            self.assertAlmostEqual(w[31],.125)

    def test_month(self):
        d=pd.DataFrame(dict(time=pd.to_datetime(['2024-01-10','2024-01-11','2024-02-01']),
                            state=[1,-1,1],r0_7=[.03,.01,-.02]))
        a,b=evaluate(d,2024,'ICP',240)
        self.assertEqual((a['best_month'],b['trades']),(1,2))
        self.assertAlmostEqual(b['without_best_pct'],-2)
        self.assertAlmostEqual(b['pct'],.94)

    def test_replay(self):
        from transfer30 import load,verify
        y=2026
        btc=load(y,'BTC','5m').open.iloc[::288]
        flags=regime(btc,'2025-12')
        bars=load(y,'ALGO','5m').resample('15min').agg(dict(open='first',high='max',
                                                          low='min',close='last',volume='sum'))
        at=slots(bars,pd.Timestamp('2026-01-01'),120)
        d=ledger(at,flags,120,bars.open,load(y,'ALGO','fundingRate'))
        verify(d)
        self.assertEqual((len(d),int((d.state==1).sum())),(159,62))
