import unittest
from datetime import date
from types import SimpleNamespace
import pandas as pd
from study65 import carry,limit_week,choose,HERE

class Check(unittest.TestCase):
    def test_calendar_week(self):
        def s(d,c): return SimpleNamespace(day=date.fromisoformat(d),coin=c)
        a,b,c,d=s('2025-01-01','A'),s('2024-12-30','B'),s('2024-12-30','A'),s('2025-01-06','B')
        self.assertEqual(limit_week([b,d,c,a]),[c,d])

    def test_offset_no_future(self):
        bars={'-1':[90,90,90,1],'0':[100,100,100,1],'7200':[999,999,999,0]}
        r=dict(bars=bars,rates={'0':-.01,'7200':.03},offset={'0':9000,'7200':1})
        flow,j,p=carry(r)
        self.assertEqual((j,len(p),flow[0]),(1,1,0))
        self.assertAlmostEqual(flow[1],-.009)
        self.assertEqual(flow[1],flow[-1])
        del bars['-1']
        with self.assertRaises(KeyError): carry(r)

    def test_first_only(self):
        s=SimpleNamespace(fp=30,sq=10,stop=(40,1.1,'stop'))
        self.assertEqual(choose(s,'combined').part,10)
        self.assertEqual(choose(s,'funding').part,30)
        s.sq=s.fp=40
        self.assertIsNone(choose(s,'combined').part)

    def test_frozen_outputs(self):
        res=pd.read_csv(HERE/'results.csv')
        self.assertEqual(len(res),20)
        self.assertFalse(res.approved.any())
        self.assertEqual(len(pd.read_csv(HERE/'family.csv')),104)
        for v in ['OKX','Binance']:
            for bp in [10,20]:
                f=pd.read_csv(HERE/f'{v}_weekly_{bp}.csv')
                w=f.groupby(pd.to_datetime(f.day).dt.to_period('W')).net
                self.assertEqual(w.size().max(),1)
                row=res[(res.venue==v)&(res.bp==bp)&(res['mode']=='weekly')].iloc[0]
                self.assertAlmostEqual(row.ex5,f.net.sum()-w.sum().clip(lower=0).nlargest(5).sum())

    def test_alarm_uses_turnover(self):
        from study65 import alarm,np
        a=np.ones((60,5))
        a[-1,2]=1.06
        a[-15:,3]=4
        self.assertIsNone(alarm(a))
        a[-15:,4]=2
        self.assertEqual(alarm(a),60)
        a[:,4]=np.nan
        self.assertIsNone(alarm(a))
