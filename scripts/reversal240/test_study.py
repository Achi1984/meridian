import unittest
from unittest.mock import patch
from study import BAR, exit_index, settle, scan, summary


class Study(unittest.TestCase):
    def setUp(self):
        self.b=[dict(open=100.,close=x,time=i*BAR,high=200.,low=50.) for i,x in
                enumerate([102.,101.9,101.8,100.8,102.,101.,100.,99.,98.])]

    def test_decision(self):
        for mode,end in [('fixed',8),('protect',4),('momentum',3),('both',3)]:
            self.assertEqual(exit_index(self.b,{},0,8,mode),end)
            self.assertEqual(exit_index(self.b[:end],{},0,8,mode),end)

    def test_not_armed(self):
        for b in self.b:
            b['close']=min(100.6,b['close'])
        self.assertEqual(exit_index(self.b,{},0,8,'both'),8)

    def test_gap_and_funding(self):
        self.b[4]['open']=95
        rates={0:.04,4*BAR:.001,5*BAR:.01}
        r=settle(self.b,rates,0,4)
        self.assertAlmostEqual(r['funding'],.95)
        self.assertAlmostEqual(r['net'],-50-.95-1.365)
        self.assertAlmostEqual(r['stress'],r['net']-1.365)

    def test_paired(self):
        with patch('study.signal',return_value=True):
            rows,pending=scan(self.b,{},0,9,120)
        self.assertEqual(pending,1)
        for group in rows.values():
            self.assertEqual(len(group),1)
            self.assertEqual(group[0]['at'],0)
            self.assertEqual(group[0]['ref'],rows['fixed'][0]['net'])

    def test_saved_and_harmed(self):
        a=[dict(net=y,ref=x,stress=y-1,early_exit=True,at=0,cost=1,funding=0.)
           for x,y in [(-2,1),(3,-1),(8,5)]]
        s=summary('X',240,'both',a,[],0)
        self.assertEqual((s['saved'],s['harmed'],s['flipped']),(1,2,1))
        self.assertEqual(s['loss_delta']+s['other_delta'],s['net']-9)
