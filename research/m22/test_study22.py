import unittest
import pandas as pd
import numpy as np
from plans22 import schedule
from study22 import limit,replay


class Reserve(unittest.TestCase):
    def test_open(self):
        self.assertEqual(limit(600,400,0,150,1),.625)
        self.assertEqual(limit(600,400,200,150,1),.5)
        self.assertEqual(limit(600,400,450,0,1),0)
        self.assertEqual(limit(600,400,0,30,.1),.1)

    def test_no_future_price(self):
        dates=pd.date_range('2020-01-02',periods=3)
        orders=pd.DataFrame(dict(btc=[0.],etf=[.25]),index=dates[:1])
        for price in (1,100):
            frame=pd.DataFrame(np.full((3,4),price,dtype=float),index=dates)
            _,_,log=replay(frame,{0:np.array([0.,1.,0.,0.])},[600]*3,
                           np.zeros((3,4)),orders,1,'reserve',None)
            self.assertEqual(log.target.iloc[0],.625)

    def test_schedule(self):
        dates=pd.to_datetime(['2019-12-02','2020-01-02','2020-02-03','2020-03-02'])
        rows=list(schedule(dates,{0:(1,0,1),1:(1,0,0),2:(1,0,1),3:(.5,0,1)}))
        self.assertEqual([r[2] for r in rows],[.25,.25,0.,.25/3])
        self.assertEqual([r[1] for r in rows],[30.,0.,30.,30.])

    def test_invalid(self):
        for x in (-1,601,float('nan')):
            with self.assertRaises(ValueError):
                limit(600,400,0,x,1)
