import unittest
from weeks import summarize, account, scale, M
from history import LOCK

T = 1651530600000


class Weeks(unittest.TestCase):
    def test_tie(self):
        r = summarize([(T+i*7*1440*M,1.) for i in range(6)],set())
        self.assertEqual(r['own'],1.)
        self.assertEqual(r['top'][0],(2022,18))
        self.assertEqual(r['common'],6.)

    def test_sell_before_buy(self):
        def ledger(lag):
            return account([(T,1.,1.,T+(240+lag)*M,{7:-.1}),
                            (T+240*M,1.,1.,T+481*M,{7:.1})],7,'loss')
        trades,ratio = ledger(5)
        self.assertEqual(ratio,.75)
        self.assertEqual(trades[-1][1],45.)
        self.assertEqual(len(ledger(6)[0]),1)

    def test_completed_bars_only(self):
        bars = [dict(high=104,low=100)]*5+[dict(high=400,low=1)]
        self.assertAlmostEqual(scale(bars),.5)
        self.assertEqual(scale([dict(high=100,low=100)]*5),1.)

    def test_simultaneous_exits(self):
        r = summarize([(T,-100.),(T,90.)],{(2022,18)})
        self.assertAlmostEqual(r['dd_pct'],1.)
        self.assertEqual(r['common'],0.)
        self.assertIsNone(r['own'])

    def test_lock(self):
        for trade in [(LOCK,1.),(True,1.),(T,float('nan'))]:
            with self.assertRaises(ValueError):
                summarize([trade],set())
