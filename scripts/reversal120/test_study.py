import unittest
from study import BAR, DAY, scan, summary, trade, validate


class StudyTests(unittest.TestCase):
    def setUp(self):
        self.b=[dict(time=i*BAR,open=100.,close=100.,low=100.,high=100.,volume=1.)
                for i in range(130)]
        self.btc=[b.copy() for b in self.b]
        self.b[99].update(close=99.,low=99.,high=103.,volume=2.)

    def run_to(self,end=109,dynamic=True):
        return scan(self.b,{},self.btc,100,end,120,dynamic)

    def test_sizing(self):
        base=self.run_to(dynamic=False)[0][0]
        self.assertAlmostEqual(base['net'],-1.4)
        self.assertAlmostEqual(self.run_to()[0][0]['net'],-.7)
        self.btc[99]['close']=99.
        self.assertEqual(self.run_to()[0][0],base)
        self.btc[100]['close']=200.
        self.assertEqual(self.run_to()[0][0],base)

    def test_open_only_exit_and_funding(self):
        self.b[108].update(low=5,high=200)
        row=trade(self.b,{100*BAR:.002,108*BAR:.001,109*BAR:.003},100,108,1000)
        self.assertAlmostEqual(row['net'],-2.4)
        self.assertAlmostEqual(row['mae'],-2.4)
        self.assertEqual(row['mfe'],0)
        self.assertAlmostEqual(row['stress'],-3.8)

    def test_peak_before_loss(self):
        self.b[100].update(high=101.)
        r=self.run_to()[0]
        self.assertEqual(summary(r)['green_high'],1)
        self.assertEqual(summary(r)['green_close'],0)
        self.assertAlmostEqual(r[0]['peak'],5-.7035)
        self.b[100].update(close=101.)
        self.assertEqual(summary(self.run_to()[0])['green_close'],1)

    def test_nonoverlap_pending(self):
        for i in (101,107):
            self.b[i].update(close=99.,low=99.,high=103.,volume=2.)
        rows,pending=self.run_to(108)
        self.assertFalse(rows)
        self.assertEqual(pending['due'],108*BAR)
        rows,pending=self.run_to(109)
        self.assertEqual(len(rows),1)
        self.assertEqual(pending['at'],108*BAR)

    def test_best_day(self):
        r=self.run_to()[0][0]
        rows=[dict(r,at=t,stress=x) for t,x in ((0,3.),(BAR,4.),(DAY,6.))]
        self.assertEqual(summary(rows)['ex_day'],6.)

    def test_gaps(self):
        series=[dict(self.b[0],time=i*BAR) for i in range(5760)]
        rates=dict.fromkeys(range(0,60*DAY,32*BAR),0.)
        validate(series,series,rates)
        with self.assertRaises(ValueError):
            validate(series,series,{})
        with self.assertRaises(ValueError):
            validate(series,series[1:]+series[:1],rates)
