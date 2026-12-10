import copy
import unittest
from unittest.mock import patch
import whale_discovery as w


def fill(t, before, side, qty, realized=0, fee=1, oid=None):
    return dict(time=t,coin='BTC',startPosition=str(before),side=side,sz=str(qty),
                closedPnl=str(realized),fee=str(fee),feeToken='USDC',tid=t,oid=oid or t)


class DiscoveryTests(unittest.TestCase):
    def test_partial_closes_share_one_cycle_and_funding(self):
        rows=[fill(1,0,'B',2),fill(2,2,'A',.5,50,oid=17),fill(4,1.5,'A',1.5,60,oid=17)]
        ev=w.cycle_metrics(rows,[dict(time=3,delta=dict(coin='BTC',usdc='-5',type='funding'))],0,5)
        self.assertEqual((ev['closingOrders'],ev['closingFills'],ev['completedCycles']),(1,2,1))
        self.assertEqual(ev['netClosedUSDC'],102)
        self.assertFalse(ev['eligible'])

    def test_flip_allocates_fee_across_two_episodes(self):
        ev=w.cycle_metrics([fill(1,0,'B',1),fill(2,1,'A',2,9,2),fill(3,-1,'B',1,-5)],[],0,5)
        self.assertEqual([c['net'] for c in ev['observedCycles']],[7,-7])
        self.assertEqual(ev['closedEquityDrawdownUSDC'],7)

    def test_chronological_checks(self):
        bad=[fill(1,0,'B',5),fill(2,3,'A',3,300)]
        ev=w.cycle_metrics(bad,[],0,5)
        self.assertEqual(ev['positionDiscontinuities'],1)
        self.assertEqual(ev['completedCycles'],0)
        self.assertFalse(ev['eligible'])
        with self.assertRaisesRegex(ValueError,'duplicate'):
            w.cycle_metrics(bad+bad,[],0,5)

    def test_no_single_winner_qualification(self):
        def simulate(pnls):
            rows=[]
            for i,n in enumerate(pnls):
                t=i*w.DAY+1
                rows.extend([fill(t,0,'B',1),fill(t+1,1,'A',1,n)])
            return w.cycle_metrics(rows,[],0,10*w.DAY)
        self.assertTrue(simulate([10,12,10,12,10])['eligible'])
        self.assertFalse(simulate([1000,3,3,3,3])['eligible'])

    def test_pages_keep_same_ms_boundary(self):
        rows=[{'time':i//3,'tid':i} for i in range(1500)]
        info=lambda req:[r for r in rows if r['time']>=req['startTime']][:500]
        self.assertEqual(w.load_events(info,'userFillsByTime',w.SEED,0,500),rows)
        with self.assertRaisesRegex(ValueError,'dense'):
            w.load_events(lambda _: [{'time':0}]*500,'userFunding',w.SEED,0,500)

    def test_seed_exception_stable_first_seen_missing_api_and_refresh_cache(self):
        addr='0x'+'1'*40
        board=lambda:dict(leaderboardRows=[dict(ethAddress=addr,windowPerformances=[
            ['month',dict(pnl='500',vlm='10000')]])])
        state={}
        def fail(req):
            raise OSError('timeout')
        now=40*w.DAY
        selected=w.discover(state,now,fail,board)
        self.assertEqual(selected,[w.SEED,addr])
        self.assertFalse(state['candidates'][addr]['paperEligible'])
        self.assertTrue(state['candidates'][w.SEED]['paperEligible'])
        self.assertFalse(state['candidates'][w.SEED]['eligible'])
        prior=copy.deepcopy(state)
        self.assertEqual(w.discover(state,now+1,None,None),selected)
        self.assertEqual(prior,state)
        w.discover(state,now+w.REFRESH,lambda _:[],board)
        self.assertEqual(state['candidates'][addr]['firstSeen'],now)
        self.assertNotIn('screenError',state['candidates'][addr])

if __name__ == '__main__':
    unittest.main()
