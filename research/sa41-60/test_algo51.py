from unittest import TestCase
from algo51 import coverage,report


class Gaps(TestCase):
    def test_duplicates(self):
        self.assertEqual(coverage(0,5,[(1,True),(1,True),(2,False),(2,True)]),
                         dict(valid=1,missing=3,explicit=1,longest=3))

    def test_empty(self):
        self.assertEqual(coverage(3,10,[])['longest'],7)

    def test_exclusive(self):
        with self.assertRaises(ValueError):
            coverage(0,1,[(1,True)])

    def test_no_pseudofills(self):
        r=report()
        self.assertIsNone(r['executable_net'])
        self.assertEqual(r['incremental_closed'],0)
        self.assertEqual([x['within_slot_60s'] for x in r['observations']],[False,True])
