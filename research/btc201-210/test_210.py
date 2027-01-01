import sqlite3,unittest
import pandas as pd
from liquidations import init,save

class Check(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        init(self.db)
        self.msg=dict(e='forceOrder',E=3000,o=dict(s='DOTUSDT',S='BUY',ap='5',z='1',T=2000))

    def tearDown(self):
        self.db.close()

    def test_repeat(self):
        self.assertEqual(save(self.db,self.msg,4000),1)
        self.assertEqual(save(self.db,self.msg,5000),0)
        self.assertEqual(self.db.execute('SELECT trade_ms,event_ms,received_ms FROM reports').fetchone(),(2000,3000,4000))

    def test_filter(self):
        self.msg['o']['s']='OTHER'
        self.assertEqual(save(self.db,self.msg,4000),0)

    def test_invalid(self):
        self.msg['o']['ap']='NaN'
        with self.assertRaises(ValueError):
            save(self.db,self.msg,4000)

    def test_controls(self):
        a=pd.read_csv('years.csv')
        for _,g in a.groupby(['year','cost']):
            u,h,l=g.itertuples()
            self.assertEqual(u.n,h.n+l.n)
            self.assertAlmostEqual(u.direct,h.direct+l.direct,5)

    def test_schedule(self):
        a=pd.read_csv('ledger.csv',parse_dates=['start']).query('cost==1')
        self.assertTrue(a.start.diff().dropna().ge(pd.Timedelta('120min')).all())
        self.assertEqual(len(a[(a.state==1)&(a.vol_ratio>=5)]),42)
