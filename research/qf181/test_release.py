import unittest
from release import ARMS, FORWARD, WEEK, diagnosis, difference, monday, report, summary, trace

T = FORWARD


def trade(net=-4):
    return dict(arm='WLD',start=T,side=-1,entry=10,qty=10,net=net,
                entry_known=T+20,exit_known=T+100)


def book(offset, bid):
    ts = T+offset
    b = dict(request=ts,asof=ts+1,received=ts+2,
             bids=dict(levels=[[bid-i,10] for i in range(20)]),
             asks=dict(levels=[[bid+1+i,10] for i in range(20)]))
    return dict(ms=T,start=ts,schema=1,obs={'WLD:book':b})


def example(release=T, net=-4, books=()):
    positions = {('WLD',T-100):{},('WLD',T):trade(net)}
    decisions = [dict(arm='WLD',start=T-100,until=release,reserved=100,G=100,status='reserved'),
                 dict(arm='WLD',start=T,until=T+100,reserved=0,G=100,status='pending_same_asset')]
    return trace(positions,decisions,books,T,T+60000)[0]


class Release(unittest.TestCase):
    def test_round_before_subtract(self):
        r = difference(trade(),dict(G=21,reserved=19))
        self.assertEqual((r['missing_contracts'],r['loss_avoided']),(1,.4))
        self.assertIsNone(difference(trade(),dict(G=19,reserved=11))['excluded_net'])

    def test_algo_units(self):
        r = difference(dict(trade(),arm='ALGO-120',qty=100),dict(G=110,reserved=0))
        self.assertEqual((r['missing_contracts'],r['excluded_net']),(1,-.4))

    def test_notional(self):
        with self.assertRaises(ValueError):
            difference(trade(),dict(G=1,reserved=2))

    def test_lock_equality(self):
        self.assertEqual(example()['last_hold_ms'],0)
        for t in (None,T+20,T+21):
            self.assertEqual(example(t)['probe']['status'],'not_cleared_before_receipt')
        self.assertEqual(example(T+19)['probe']['status'],'unavailable')

    def test_signs(self):
        r = summary([example(),example(net=3)])
        self.assertEqual(r['complete_effect'],1)
        self.assertEqual(r['closed_only']['profit_missed'],3)
        self.assertEqual(r['closed_only']['loss_avoided'],4)

    def test_open(self):
        d = dict(G=100,reserved=0)
        c = dict(difference(dict(trade(),exit_known=None),d),status='reduced')
        self.assertIsNone(summary([example(),c])['complete_effect'])
        self.assertIsNone(summary([])['complete_effect'])

    def test_short_and_fee(self):
        r = example(books=[book(21,101),book(101,99)])['probe']
        self.assertEqual(r['entry']['side'],'bids')
        self.assertEqual(r['exit']['side'],'asks')
        self.assertAlmostEqual(r['before_funding'],10-2010*.0008)

    def test_first_invalid(self):
        b = book(21,101)
        b['obs']['WLD:book']['asof']=T+20
        self.assertEqual(example(books=[b,book(30,102),book(101,99)])['probe']['status'],'unavailable')

    def test_week_watermark(self):
        end = monday(T)+2*WEEK
        marks = dict.fromkeys(ARMS,end)
        audit = dict(pins={},begin=T,end=end)
        for lag in (1,0):
            marks['WLD']=end-lag
            result = report([],{},marks,[],audit,dict(pins={},phases={}))
            partial,full = result['forward_entry_weeks'].values()
            self.assertFalse(partial['journal_week_complete'])
            self.assertEqual(full['journal_week_complete'],lag==0)
            self.assertIsNone(full['eligible_effect'])
