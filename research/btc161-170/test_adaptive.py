import unittest
from adaptive import catchup,pd

class Check(unittest.TestCase):
    def test_limit(self):
        for close,v,result in [(100,10,False),(100.07,10,True),(100.071,10,False),(100.01,9,False)]:
            self.assertEqual(catchup(100,close,v,[9,11]*30),result)

    def test_invalid(self):
        for a in [[1]*59,[1]*59+[float('nan')],[-1]*60]:
            with self.assertRaises(ValueError):
                catchup(1,1,1,a)

    def test_parity(self):
        a=pd.read_csv('../btc151-160/ledger.csv').query('early==0')
        b=pd.read_csv('events.csv').query('h==120')
        for mode in ('maker','taker'):
            for cost in (1,2):
                x=a[a.scale==cost].set_index('start')[mode]
                y=b[(b['mode']==mode)&(b.cost==cost)].set_index('start').pnl
                pd.testing.assert_series_equal(x,y,check_names=False,atol=1e-8)

    def test_clock(self):
        a=pd.read_csv('events.csv',parse_dates=['fill','start','end'])
        self.assertEqual(len(a),159*16)
        self.assertTrue(((a.end-a.start)==pd.to_timedelta(a.h,unit='min')).all())
        self.assertTrue(((a.fill-a.start)[a.kind=='catch']==pd.Timedelta(minutes=2)).all())
        self.assertTrue((a[a.kind=='skip'].pnl==0).all())
