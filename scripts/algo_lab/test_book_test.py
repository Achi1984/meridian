import unittest
from book_test import BAR, DAY, check, compare, load_case, proposals, score


class ALGOBookTests(unittest.TestCase):
    def setUp(self):
        self.c=load_case('early')
        self.snap=dict(bid=.10443,ask=.10445,book_ms=self.c['at']+500,
                       bids=[[.10443-i*.00001,5] for i in range(5)],
                       asks=[[.10445+i*.00001,4] for i in range(5)])

    def test_baselines(self):
        for w in ('early','late'):
            c=load_case(w)
            self.assertAlmostEqual(score(c,c['opens'][0],False)['net'],c['control_net'])

    def test_tape(self):
        def tape(items):
            self.assertEqual(items[0]['volume'],self.c['volume'])
            return {0,1},{1:dict(through_ms=self.c['at']+1001,through_price=.10441)}
        arms=compare(self.c,self.snap,tape)['arms']
        self.assertEqual(arms['prior']['status'],'cross')
        self.assertEqual(arms['smart']['status'],'through_model')
        self.assertAlmostEqual(arms['smart']['entry'],self.snap['bid'])
        self.assertLess(arms['smart']['stress'],arms['smart']['net'])

    def test_missing_and_late(self):
        with self.assertRaises(ValueError):
            compare(self.c,self.snap,lambda items: (set(),{}))
        with self.assertRaises(ValueError):
            proposals(self.c,dict(self.snap,book_ms=self.c['at']+1001))
        with self.assertRaises(ValueError):
            compare(self.c,self.snap,lambda _: ({0,1},{1:dict(
                through_ms=self.c['at']+BAR,through_price=.10441)}))

    def test_depth_and_no_trade(self):
        self.snap['asks'][0][1]=100
        arms=compare(self.c,self.snap,lambda _:({0,1},{}))['arms']
        self.assertEqual(arms['smart']['status'],'filter')
        self.assertEqual(arms['smart']['net'],0)

    def test_funding(self):
        c=dict(self.c, at=DAY-4*BAR,previous_at=DAY-5*BAR,opens=[1]*5)
        with self.assertRaises(ValueError):
            check(c)
        c['funding']={str(DAY):-.001}
        check(c)
        self.assertAlmostEqual(score(c,1,True)['net'],.1)
