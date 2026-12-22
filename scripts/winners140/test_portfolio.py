import unittest
from portfolio import advance, DAY, START

T=21000*DAY


def row(b='A', **fields):
    r=dict(branch=b,role='paper',version='test',family='mr',source_blob_sha='a'*40,
           start_ms=T-10*DAY, observed_ms=T,health='fresh',closed=30,open=0,pending=0,
           initial_usdt=1000,total_net_usdt=100,stress_total_usdt=80,realized_net_usdt=100,
           max_drawdown_pct=2)
    return dict(r,**fields)


class PortfolioTest(unittest.TestCase):
    def test_forward_only(self):
        p=advance(None,[row()],[],T)
        self.assertAlmostEqual(p['net'],0)
        self.assertEqual(p,advance(p,[row()],[],T))
        updated=row(observed_ms=T+1000,closed=31,total_net_usdt=111,stress_total_usdt=89)
        n=advance(p,[updated],[],T+1000)
        self.assertAlmostEqual(n['net'],START/300)
        self.assertAlmostEqual(n['stress_net'],START/3*9/1100)
        self.assertAlmostEqual(advance(n,[updated],[],T+2000)['net'],n['net'])
        self.assertEqual(p['last'],T)

    def test_missing_and_recovery(self):
        p=advance(None,[row()],[],T)
        for data in ([],[row(start_ms=T-DAY)],[row(closed=29)],[row(total_net_usdt=120)]):
            n=advance(p,data,[],T+1000)
            self.assertIsNone(n['net'])
            self.assertEqual(n['gaps'],['A'])
            self.assertAlmostEqual(advance(n,[row()],[],T+2000)['net'],0)

    def test_no_pre_admission_profit(self):
        p=advance(None,[row(observed_ms=T-1800000)],[],T)
        for t,stamp,net in [(1,T-900000,110),(2,T+1,120),(3,T+2,130)]:
            p=advance(p,[row(observed_ms=stamp,total_net_usdt=net)],[],T+t)
            self.assertAlmostEqual(p['net'],0 if t<3 else START/3*10/1120)

    def test_no_reentry_after_halt(self):
        p=advance(None,[row()],[],T)
        q=advance(p,[row(observed_ms=T+1,total_net_usdt=-500,stress_total_usdt=-550)],[],T+1)
        self.assertTrue(q['paused'])
        self.assertIsNone(q['slots'][0]['holding'])
        self.assertEqual(advance(q,[row(observed_ms=T+2)],[],T+2)['net'],q['net'])

    def test_cash_and_risk(self):
        for fields in (dict(open=1),dict(closed=29),dict(pending=1),dict(health='stale'),
                       dict(role='forward'),dict(max_drawdown_pct=15),dict(realized_net_usdt=-1),
                       dict(stress_total_usdt=None),dict(stress_total_usdt=-1),
                       dict(branch='mr-paper-mr09'),dict(observed_ms=T+1)):
            self.assertFalse(advance(None,[row(**fields)],[],T)['eligible'])

    def test_rank_and_hold(self):
        rows=[row(str(i),stress_total_usdt=50+i) for i in range(4)]
        p=advance(None,rows,[],T)
        self.assertEqual([s['holding']['branch'] for s in p['slots']],['3','2','1'])
        rows[3].update(observed_ms=T+DAY,open=1,total_net_usdt=-500,stress_total_usdt=-600)
        n=advance(p,rows,[],T+DAY)
        self.assertTrue(n['paused'])
        self.assertEqual(n['slots'][0]['holding']['branch'],'3')
        self.assertIsNone(n['slots'][1]['holding'])
        self.assertRaises(ValueError,advance,n,rows,[],T)
