import copy
import unittest

from whale_copy_books import HOUR, TAKER_FEE, apply_funding, new_books, observe, summary


class PaperBooks(unittest.TestCase):
    def setUp(self):
        self.b = new_books()
        apply_funding(self.b,[],0)

    def see(self,t,qty,**kw):
        q = kw.pop('q',dict(at=t,bid=99,ask=100,bidSize=50,askSize=50))
        return observe(self.b,'alice',t,qty,q,kw.pop('trend',1),event_at=kw.pop('ev',t),**kw)

    def test_baseline_order_lifecycle_gap_and_retry(self):
        self.see(1,8)
        self.see(2,12)
        self.see(3,3)
        self.assertEqual(self.b['accounts']['direct']['fills'],[])
        self.see(4,0)
        self.see(5,2)
        self.see(6,4)
        self.see(7,1)
        p=self.b['accounts']['direct']['positions']['alice']
        self.assertAlmostEqual(p['qty'],200/(100*(1+TAKER_FEE))/4)
        self.see(8,1,continuous=False,q=None)
        self.assertNotEqual(p['qty'],0)
        self.see(9,1)
        self.see(10,4)
        self.assertEqual(p['qty'],0)
        self.assertEqual(summary(self.b)['direct']['closed'],1)
        snapshot=copy.deepcopy(self.b)
        self.see(10,4)
        self.assertEqual(self.b,snapshot)
        with self.assertRaises(ValueError):
            self.see(10,5)

    def test_trend_filter_short_flip_fees_mark_and_capacity(self):
        self.see(1,0)
        self.see(2,10,trend=-1)
        self.assertEqual(summary(self.b)['trend']['open'],0)
        self.assertAlmostEqual(summary(self.b)['direct']['equity'],999-(99+100)*TAKER_FEE)
        self.see(3,-2,trend=-1)
        self.assertEqual(summary(self.b)['trend']['open'],1)
        self.assertEqual(summary(self.b)['direct']['closed'],1)
        self.see(4,-200)
        for a in self.b['accounts'].values():
            p=a['positions']['alice']
            self.assertLessEqual(abs(p['qty'])*99,200)
            self.assertGreater(a['fills'][-1]['fee'],0)
        self.see(5,0)
        for a in self.b['accounts'].values():
            self.assertAlmostEqual(a['balance'],1000+sum(c['net'] for c in a['cycles']))

    def test_unqualified_late_and_depth(self):
        self.see(1,0)
        self.see(2,1,eligible=False)
        self.see(3,2,eligible=True)
        self.see(4,0)
        self.see(300000,1,ev=5)
        self.see(300001,0)
        self.see(300002,1,q=dict(at=300002,bid=99,ask=100,bidSize=1,askSize=.001))
        self.see(300003,1)
        self.assertEqual(self.b['accounts']['direct']['fills'],[])
        self.see(300004,0)
        self.see(300005,1)
        self.see(300006,2,eligible=False)
        self.see(300007,1,eligible=False)
        self.assertAlmostEqual(self.b['accounts']['direct']['positions']['alice']['qty'],.5)

    def test_fresh_add_ignores_previously_skipped_add(self):
        self.see(1,0)
        self.see(2,10)
        self.see(300000,20,ev=3)
        self.see(300001,21)
        self.assertAlmostEqual(self.b['accounts']['direct']['positions']['alice']['qty'],1.1)

    def test_late_pending_exit_cannot_join_new_cycle(self):
        self.see(1,0)
        self.see(2,1)
        self.see(3,0,q=None)
        self.see(4,-1,trend=-1)
        a=self.b['accounts']['direct']
        self.assertEqual(len(a['cycles']),2)
        self.assertEqual(a['cycles'][0]['end'],4)
        self.assertEqual(a['cycles'][1]['start'],4)
        self.assertEqual([f['side'] for f in a['fills']],['buy','sell','sell'])
        self.assertLess(a['positions']['alice']['qty'],0)

    def test_hourly_funding_recovery_after_close(self):
        self.see(1,0)
        self.see(1000,1)
        apply_funding(self.b,[],HOUR)
        self.see(HOUR+1,0)
        a=self.b['accounts']['direct']
        previous=a['balance']
        self.assertFalse(summary(self.b)['direct']['fundingVerified'])
        self.assertTrue(summary(self.b)['direct']['perWallet']['alice']['closedPerformanceProvisional'])
        receipt=dict(at=HOUR,rate=.001,mark=100)
        apply_funding(self.b,[receipt],HOUR+1)
        apply_funding(self.b,[receipt],HOUR+1)
        self.assertAlmostEqual(previous-.1,a['balance'])
        self.assertAlmostEqual(1000+a['cycles'][0]['net'],a['balance'])
        self.assertTrue(summary(self.b)['direct']['fundingVerified'])

    def test_insufficient_exit_depth_persists_until_fresh_quote(self):
        self.see(1,0)
        self.see(2,1)
        self.see(3,0,q=dict(at=2,bid=99,ask=100,bidSize=10,askSize=10))
        self.assertEqual(summary(self.b)['direct']['open'],1)
        self.see(4,0)
        self.assertEqual(summary(self.b)['direct']['closed'],1)

    def test_direct_witness_cash_and_zero_settlement(self):
        self.see(1,0)
        self.see(2,1)
        account=self.b['accounts']['direct']
        previous=account['balance']
        receipts=[dict(at=HOUR,rate=.001,cashPerBTC=-.1234),dict(at=2*HOUR,rate=0,cashPerBTC=0)]
        apply_funding(self.b,receipts,2*HOUR)
        self.assertAlmostEqual(account['balance'],previous-.1234)
        self.assertEqual([x['cashPerBTC'] for x in account['funding']],[-.1234,0])
        self.assertNotIn('mark',account['funding'][0])
        self.assertTrue(summary(self.b)['direct']['fundingVerified'])
