import unittest
from capital import account,weight,pd

class Capital(unittest.TestCase):
    def test_weight(self):
        self.assertEqual(weight([1]*29),0)
        self.assertEqual(weight([.1]*30),.125)
        self.assertEqual(weight([0]*30),0)
        self.assertEqual(weight([-.1]*30),0)
        self.assertAlmostEqual(weight([.5,-.4]*15),.03125)
        for x in (-1,float('inf'),float('nan')):
            with self.assertRaises(ValueError):
                weight([x])

    def test_budget(self):
        d=pd.read_csv('trace.csv')
        self.assertTrue((d.amount<=250).all())
        self.assertTrue((d[d.n<30].amount==0).all())
        self.assertTrue((d[d.status.isin(['blocked','skip'])].amount==0).all())

    def test_controls(self):
        a=pd.read_csv('accounts.csv')
        for name,val in [('maker',1027.886372),('taker',1023.74269)]:
            x=a[(a['mode']==name)&(a.cost==1)&(a.book=='120')].iloc[0]
            self.assertAlmostEqual(x.kelly,val,5)

    def test_strict_history(self):
        d=pd.read_csv('../btc161-170/events.csv',parse_dates=['start','end','fill'])
        g=d.query("mode=='taker' and cost==1 and state==1").copy()
        t=sorted(g.start.unique())
        g.loc[g.start==t[29],'end']=t[30]
        r,_=account(g,False)
        self.assertEqual(r[30]['n'],29)
        self.assertEqual(r[30]['weight'],0)
        g.loc[g.start==t[29],'end']=t[30]+pd.Timedelta(minutes=1)
        self.assertEqual(account(g,False)[0][30]['status'],'blocked')

    def test_no_future(self):
        g=pd.read_csv('../btc161-170/events.csv',parse_dates=['start','end','fill']).query("mode=='maker' and cost==1 and state==1").copy()
        r,_=account(g,True)
        g.loc[g.start>=r[50]['start'],'pnl']=100
        self.assertEqual(r[:50],account(g,True)[0][:50])
