import unittest
from mt31 import ledger, report


class Contracts(unittest.TestCase):
    def setUp(self):
        self.days=['2026-03-16','2026-03-17','2026-03-18','2026-03-19']
        self.exp={'A':'2026-03-18','B':'2026-04-17'}
        self.rows=[dict(day=d,old=a,new=b,target=t,old_close=x,new_close=y,
                        fee_bps=12,financing_paid=f) for d,(a,b,t,x,y,f) in zip(
            self.days,[('A','A',2,10,10,0),('A','A',2,-5,-5,.5),
                       ('A','B',2,10,15,-.1),('B','B',0,16,16,.6)])]

    def value(self):
        return ledger(self.rows,self.days,self.exp,10,1000)

    def test_signed(self):
        for sign in [1,-1]:
            for r in self.rows:
                r['target']=abs(r['target'])*sign
            result=self.value()
            self.assertEqual(result['rolls'],1)
            self.assertAlmostEqual(result['gross'],20*sign)
            self.assertAlmostEqual(result['fees'],1.224)
            self.assertAlmostEqual(result['net'],20*sign-1.224-1)

    def test_missing(self):
        for key in ['fee_bps','new_close','financing_paid','old_close','new','old','target']:
            val=self.rows[2].pop(key)
            with self.assertRaises(ValueError):
                self.value()
            self.rows[2][key]=val

    def test_gap(self):
        self.rows.pop(1)
        with self.assertRaises(ValueError):
            self.value()

    def test_expired(self):
        self.exp['A']='2026-03-17'
        with self.assertRaises(ValueError):
            self.value()

    def test_open(self):
        self.rows[-1]['target']=1
        with self.assertRaises(ValueError):
            self.value()

    def test_pins(self):
        r=report()
        self.assertIsNone(r['corrected_historical_net'])
        self.assertEqual(r['verified_days'],0)
        x=r['model_weights_only'][-1]
        self.assertEqual(x['short_abs_pct_by_group']['ETF'],6.61)
        self.assertAlmostEqual(x['illustrative_etf_borrow_usd_per_day_per_1000_at_1pp_pa'],.661/365)
