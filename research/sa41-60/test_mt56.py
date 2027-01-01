import unittest
from mt56 import MARKETS, inspect, report


def sample():
    a,b='2026-12-30','2026-12-31'
    return dict(id='MERIDIAN-MT-FORWARD',mode='paper',firstAllocation=a,
                asOf='2027-01-01T04:00:00+00:00',curve=[[a,1.],[b,1.]],
                weights=dict.fromkeys(MARKETS,0),
                finalByMarket={d:dict.fromkeys(MARKETS,True) for d in (a,b)},
                financingIntervals=[{'from':a,'to':b,'instrument':m,'paid':0} for m in MARKETS])


class MT56(unittest.TestCase):
    def test_pins(self):
        r=report()
        self.assertEqual((r['distinct_snapshots'],r['duplicate_snapshots']),(3,1))
        self.assertEqual((len(r['revisions']),r['prior_day_revisions']),(4,2))
        self.assertEqual((r['expected_cells'],r['recorded_cells']),(135,0))
        self.assertIsNone(r['financing_paid'])

    def test_zero_and_credit(self):
        s=sample()
        self.assertEqual(inspect([s])['financing_paid'],0)
        s['financingIntervals'][0]['paid']=-.4
        self.assertEqual(inspect([s])['financing_paid'],-.4)
        s['financingIntervals'].pop()
        self.assertIsNone(inspect([s])['financing_paid'])

    def test_missing_calendar(self):
        s=sample()
        s['curve'].pop()
        self.assertEqual(inspect([s])['missing_curve_dates'],['2026-12-31'])
        self.assertIsNone(inspect([s])['financing_paid'])
        s=sample()
        del s['finalByMarket']['2026-12-30']['CL']
        self.assertIsNone(inspect([s])['financing_paid'])

    def test_conflicts(self):
        s=sample()
        with self.assertRaises(ValueError):
            inspect([s,dict(s,asOf='2027-01-01T02:00:00+00:00')])
        with self.assertRaises(ValueError):
            inspect([s,dict(s,costsPct=1)])

    def test_duplicate_payment(self):
        s=sample()
        s['financingIntervals'].append(s['financingIntervals'][0])
        with self.assertRaises(ValueError):
            inspect([s])
