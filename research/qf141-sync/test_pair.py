import unittest
from collections import defaultdict
from sync141 import check, MIN
from test_sync import SOURCE, SLOT, KNOWN, sample, quote


class Pair(unittest.TestCase):
    def setUp(self):
        self.early = sample()
        self.late = dict(sample(KNOWN+MIN+500, 101), ms=SLOT+MIN, trigger=SLOT+MIN)
        self.index = defaultdict(list, {(SOURCE,SLOT):[self.early],
                                        (SOURCE,SLOT+MIN):[self.late]})
        self.slots = {SLOT:dict(source=SOURCE, arms={'WLD':dict(received=KNOWN,
            events=[dict(action='exit', at=SLOT, side=1, provisional=True)])})}
        a = quote([self.early])
        b = quote([sample(bid=101)])
        for k in ('request','asof','received'):
            b[k] += MIN
        self.ref = dict(early=a,late=b,status='paired',net_delta=a['net']-b['net'])
        self.event = dict(arm='WLD',phase='technical',model_seen=KNOWN,bar=SLOT,
                          journal_seen=KNOWN+MIN,position_side=1,selection='first',
                          windows={'journal':{'strict':self.ref}})

    def test_signed_delta(self):
        result = check(self.event,self.slots,self.index)
        self.assertEqual(result['status'],'paired')
        self.assertAlmostEqual(result['delta'],-2*(1-.0008))

    def test_parallel_source_same_price(self):
        self.index['other',SLOT].append(dict(self.early,source='other'))
        self.index[SOURCE,SLOT] = [sample(KNOWN+551)]
        result = check(self.event,self.slots,self.index)
        self.assertEqual(result['prior_sources'],['other'])
        self.assertEqual(result['request_difference_ms'],51)
        self.assertTrue(result['same_cash_flow'])
        self.assertIsNone(result['delta'])

    def test_no_budget_and_shared(self):
        self.ref['status']='shared_book'
        self.assertEqual(check(self.event,self.slots,self.index)['status'],'upstream_shared_book')
        self.event['selection']='no_budget'
        self.assertIsNone(check(self.event,self.slots,self.index)['delta'])

    def test_missing_late(self):
        del self.index[SOURCE,SLOT+MIN]
        self.assertEqual(check(self.event,self.slots,self.index)['status'],'unverified_journal_book')
