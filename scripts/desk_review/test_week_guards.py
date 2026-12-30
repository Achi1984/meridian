from unittest import TestCase
from week_pairs import compare


class GuardTests(TestCase):
    def setUp(self):
        self.rows = [(i, 0, 0, 0, 0, 500) for i in range(12)]

    def test_bad_rows(self):
        for row in [(1,0,0,0,0,500), (0,0,0,0,0,501), (0,0,-1,0,0,500),
                    (0,0,0,-1,0,500), (0,True,0,0,0,500), (0,0,0,0,0,0),
                    (0,-100000,0,0,0,500), (0,-99900,0,0,0,500)]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                compare(self.rows, [row]+self.rows[1:])
        with self.assertRaises(ValueError):
            compare(self.rows[:-1], self.rows[:-1])

    def test_same_exclusions_on_cost_reversal(self):
        other = [(0, 310, 100, 100, -10, 500)] + [(i,100,0,0,0,500) for i in range(1,7)]
        r = compare(self.rows, other+self.rows[7:])
        self.assertEqual(r['removed'], [0,1,2,3,4])
        self.assertEqual(r['double']['delta'], 500)
        self.assertEqual(r['combined']['delta'], 200)

    def test_losses_remain(self):
        r = compare(self.rows, [(0,-1000,0,0,0,500)]+self.rows[1:])
        self.assertEqual(r['removed'], [])
        self.assertEqual(r['combined']['candidate_dd'], 0.01)
