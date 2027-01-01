from datetime import date, timedelta
import unittest
from unittest.mock import patch
from wallet300 import align, account, COSTS


def sample(n=30):
    dates = [date(2025,1,1)+timedelta(days=i*4) for i in range(n)]
    dates += [date(2026,1,1),date(2026,1,5)]
    e = [dict(date=str(d),side=1,confirmed=1,reason='observed') for d in dates]
    p = [dict(date=str(d),side=1,bp=bp,confirmed=1,hold=.1,trail=.2)
         for d in dates for bp in COSTS]
    return e,p


class WalletChecks(unittest.TestCase):
    def test_closed_only(self):
        e,p = sample(29)
        out,tape = account(align(e,p),'hold',11)
        self.assertEqual([x['n_prior'] for x in tape],[29,30])
        self.assertEqual([x['reason'] for x in tape],['warmup','take'])
        self.assertAlmostEqual(out['end_usdt'],1001)
        self.assertAlmostEqual(out['matched_usdt'],1000*1.0005**2)

    def test_gate_conditions_both_history_and_control(self):
        e,p = sample()
        e[0]['confirmed']=e[-2]['confirmed']=0
        for row in p[:2]+p[-4:-2]:
            row.update(confirmed=0,hold=-1)
        out,tape = account(align(e,p),'confirmed',11)
        self.assertEqual([x['n_prior'] for x in tape],[29,29])
        self.assertEqual(out['filter_avoided_usdt'],10)
        self.assertEqual(out['kelly_missed_usdt'],1)
        self.assertAlmostEqual(out['fixed_usdt'],1001)
        self.assertEqual(out['matched_usdt'],1000)

    def test_risk_and_drawdown(self):
        e,p = sample()
        p[-4]['hold']=-1
        out,tape = account(align(e,p),'hold',11)
        self.assertEqual(tape[0]['margin'],10)
        self.assertEqual(tape[0]['notional'],30)
        self.assertAlmostEqual(out['dd_pct'],1)
        self.assertAlmostEqual(out['end_usdt'],990.99)
        self.assertAlmostEqual(account(align(e,p),'trail',11)[0]['end_usdt'],1000*1.002**2)
        with patch('wallet300.weight',return_value=.01001), self.assertRaises(ValueError):
            account(align(e,p),'hold',11)

    def test_no_hindsight(self):
        e,p = sample()
        old = account(align(e,p),'hold',11)[1]
        p[-4]['hold']=-1
        p[-2]['hold']=10
        new = account(align(e,p),'hold',11)[1]
        self.assertEqual(old[0]['weight'],new[0]['weight'])

    def test_no_confirmation(self):
        e,p = sample()
        for row in e+p:
            row['confirmed']=0
        out,_ = account(align(e,p),'confirmed',22)
        self.assertEqual(out['eligible'],0)
        self.assertEqual(out['fixed_usdt'],1000)

    def test_invalid_or_partial(self):
        e,p = sample()
        for bad in [p[:-1],p[:-2],p+p[:1]]:
            with self.assertRaises(ValueError):
                align(e,bad)
        for override in [dict(confirmed=0),dict(side=-1),dict(bp=0),dict(hold=-1.1),
                         dict(hold=float('nan')),dict(trail=float('inf'))]:
            with self.assertRaises(ValueError):
                align(e,p[:-1]+[dict(p[-1],**override)])

    def test_schedule(self):
        e,p=sample()
        with self.assertRaises(ValueError):
            align(e+e[:1],p)
        with self.assertRaises(ValueError):
            align(e+[dict(date='2026-01-03',side=1,reason='gap')],p)
        e[-1]['reason']='gap'
        with self.assertRaises(ValueError):
            align(e,p)
        self.assertEqual(len(align(e,p[:-2])),31)


if __name__ == '__main__':
    unittest.main()
