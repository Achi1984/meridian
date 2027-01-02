import unittest
from audit import compare, run


class Attribution(unittest.TestCase):
    def test_signed_changes(self):
        old = [(1,'A',10,2,6,1),(3,'B',10,4,-3,1)]
        new = [(1,'A',5,2,3,.5),(3,'C',10,4,8,2)]
        result = compare(old,new)
        self.assertEqual(result['resized'], [1,-2])
        self.assertEqual(result['added'], [1,4])
        self.assertEqual(result['removed'], [1,5])
        self.assertEqual(result['delta'], 7)

    def test_duplicates(self):
        with self.assertRaises(ValueError):
            compare([(1,'A',10,2,6,1)]*2, [])

    def test_price_drift(self):
        with self.assertRaises(ValueError):
            compare([(1,'A',10,2,6,1)], [(1,'A',10,2,7,1)])

    def test_published_windows(self):
        rows = run()
        self.assertEqual(len(rows),10)
        self.assertEqual(rows['PF182']['resized'][0],35)
        self.assertEqual(rows['PF184']['removed'][0],1)
