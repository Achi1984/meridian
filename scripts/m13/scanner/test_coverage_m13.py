import unittest
from coverage_m13 import audit, timestamp, STEP


class Coverage(unittest.TestCase):
    def setUp(self):
        time = '2026-12-23T12:00:00Z'
        now = timestamp(time)
        self.asset = dict(id='dash', symbol='dash', rank=101, fresh=True,
                          observedAt=time, metrics={'priceUsd': 4.0})
        self.snapshot = dict(assets=[self.asset], coverage={}, observedAt=time)
        self.bars = [[now-(12-i)*STEP,4,5,3,4,100] for i in range(12)]
        self.scan = dict(observed_ms=now, expanded_ids=['dash'],
                         results={'dash':dict(symbol='DASH-USDT',bars5m=self.bars)})

    def report(self):
        return audit(self.snapshot,dict(scanner=self.scan))

    def test_queue_is_research_only(self):
        result = self.report()
        self.assertEqual(len(result['recheck_only']),1)
        self.assertFalse(result['execution_allowed'])
        self.assertEqual(len(result['missing']),999)
        self.assertNotIn('intervals',self.asset)

    def test_stale_not_replaced(self):
        self.asset['observedAt']='2026-12-23T11:29:59Z'
        self.snapshot['coverage']['alternatePrices']={'unresolved':{'dash':'illiquid'}}
        self.assertEqual(self.report()['stale'],{'dash':'illiquid'})
        self.assertEqual(self.report()['recheck_only'],[])

    def test_gap(self):
        self.bars[-1][0]-=STEP
        self.assertEqual(self.report()['excluded'],{'bars':1})

    def test_duplicate_symbol(self):
        self.snapshot['assets'].append(dict(self.asset,id='other',rank=200))
        self.assertEqual(self.report()['excluded'],{'identity':1})

    def test_future_reference(self):
        self.scan['observed_ms']+=1
        self.assertEqual(self.report()['excluded'],{'time':1})

    def test_rank_conflict(self):
        self.snapshot['assets'].append(dict(self.asset,id='other'))
        with self.assertRaises(ValueError):
            self.report()

    def test_invalid_price(self):
        self.asset['metrics']['priceUsd']=float('nan')
        self.assertEqual(self.report()['fresh'],0)

    def test_already_mapped(self):
        self.asset['intervals']={'market':{'exchange':'okx'}}
        self.assertEqual(self.report()['excluded'],{'existing':1})
