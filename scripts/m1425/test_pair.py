from datetime import date, datetime, timezone
import unittest
from pair import BAR, DAY, END, START, leg, rows, signal, summarize


class PairTest(unittest.TestCase):
    def test_past_only(self):
        btc = {0:(100,100),DAY-BAR:(100,102)}
        eth = {0:(100,100),DAY-BAR:(100,103)}
        self.assertEqual(signal(btc,eth,DAY),1)
        eth[DAY]=(50,1)
        self.assertEqual(signal(btc,eth,DAY),1)
        self.assertEqual(signal(eth,btc,DAY),-1)
        self.assertEqual(signal(btc,btc,DAY),0)

    def test_cost_and_funding(self):
        b = {0:(100,100),DAY:(110,110)}
        r = {0:.5,DAY:.001}
        pnl,turnover = leg(b,r,0,1)
        self.assertAlmostEqual(pnl,49.45)
        self.assertAlmostEqual(turnover,1050)
        self.assertEqual(leg(b,r,0,-1),(-pnl,turnover))

    def test_scope(self):
        self.assertEqual(datetime.fromtimestamp(START//1000,timezone.utc).year,2025)
        self.assertEqual(END,1796083200000)
        with self.assertRaises(ValueError):
            next(rows(None,'ETH','15m','2027-01'))

    def test_loss_week(self):
        data=[(date(2025,1,2),1,-1),(date(2025,1,8),-5,-7)]
        r=summarize(data,{'2025-01':-1,'2025-02':1},'all')
        self.assertAlmostEqual(r['weekly_corr'],-1)
        self.assertEqual(r['positive_in_loss'],1)
        self.assertEqual(r['net_in_loss'],1)
