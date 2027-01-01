import unittest
from algo26 import capacity,report


class Coverage(unittest.TestCase):
    def test_capacity(self):
        r=report()
        self.assertEqual((r['expected'],r['capacity']['observed'],r['duplicates']),(875,870,180))
        self.assertEqual(r['capacity']['full'],870)
        self.assertIsNone(r['execution_net'])
        self.assertGreater(r['first_book'],r['last_log']+60000)

    def test_no_fill(self):
        r=capacity([[0,1,1,'x',2,3,[['1','99']],[['0.9','100']]]])
        self.assertEqual(r['full'],0)
        self.assertIsNone(r['median_bp'])

    def test_stale(self):
        r=capacity([[0,1,1,'x',2,60002,[['1','100']],[['0.9','100']]]])
        self.assertEqual(r['excluded'],{'timing':1})
