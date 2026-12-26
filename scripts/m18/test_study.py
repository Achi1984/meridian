import unittest
import pandas as pd
import numpy as np
from features import gates,market,guard
from study import stress,holm,week

class Tests(unittest.TestCase):
    def setUp(self):guard()
    def test_strict(self):
        x=pd.DataFrame({'B':[.6,.4,.5,.5],'R':[.1,-.1,.1,.1],'V':[1,1.1,1,1.1],
            'E':[.02,-.01,.01,0],'C':[.01,.01,-.01,.02]})
        l,s,p=gates(x)
        self.assertEqual(list(l),[True,False,False,False])
        self.assertEqual(list(s),[False,True,False,False])
        self.assertEqual(list(p),[False,True,False,False])
    def test_lookahead(self):
        x=pd.DataFrame(np.arange(160).reshape(40,4)+1.,columns=['ETHUSDT','BTCUSDT','ALTUSDT','OLDUSDT'])
        v=x.copy()
        a=market(x,v,['ETH','BTC'])
        x.loc[30:,:]=np.nan
        v.loc[29:,:]=999999
        b=market(x,v,['ETH','BTC'])
        pd.testing.assert_series_equal(a.loc[30],b.loc[30])
        self.assertEqual(b.at[30,'basket_n'],2)
    def test_week(self):
        d=pd.DataFrame({'day':pd.to_datetime(['2024-01-07','2024-01-08'])})
        self.assertEqual(list(week(d).dt.day),[1,8])
    def test_multiplicity(self):
        np.testing.assert_allclose(holm([.02,.01,1,.012]),[.04,.04,1,.04])
    def test_removal(self):
        q=pd.DataFrame({'pnl':[10.,3.,-4.,-1.],'wk':[0,0,0,1]})
        self.assertEqual(stress(q),[4,8.,-1.,-5.,-1.])
if __name__=='__main__':unittest.main()
