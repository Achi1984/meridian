import unittest

from filter170 import score


class FilterTest(unittest.TestCase):
    def setUp(self):
        self.data = dict(a=[1]*24, b=[2,-1,0]*8, c=[1]*21+[0]*3,
                         d=[0]*24, e=[-1]*24)

    def test_exact_tails_holm_and_ties(self):
        result = score(self.data)
        self.assertEqual(result['a']['p'], 1/256)
        self.assertEqual(result['a']['adjusted'], 5/256)
        self.assertTrue(result['a']['passed'])
        self.assertEqual(result['b'], result['a'])
        self.assertEqual(result['c']['p'], 9/256)
        self.assertEqual(result['c']['adjusted'], 27/256)
        self.assertFalse(result['c']['passed'])
        self.assertEqual(result, score(dict(reversed(list(self.data.items())))))

    def test_idle_zeros_stay_in_blocks(self):
        self.data['a'] = [0, 0, 1]*8
        self.data['b'] = [1, 1, -2]*8
        result = score(self.data)
        self.assertTrue(result['a']['passed'])
        for key in ('b', 'd', 'e'):
            self.assertEqual(result[key]['p'], 1.)
            self.assertEqual(result[key]['adjusted'], 1.)
            self.assertFalse(result[key]['passed'])

    def test_fail_closed(self):
        for bad in ([1]*23, [1]*25, [True]*24, [float('nan')]*24, [float('inf')]*24):
            self.assertRaises(ValueError, score, dict(self.data, a=bad))
        self.assertRaises(ValueError, score, dict(self.data, f=[1]*24))
        self.data.pop('e')
        self.assertRaises(ValueError, score, self.data)
