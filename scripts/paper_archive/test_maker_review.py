import unittest

from maker_review import snapshot


class MarkTest(unittest.TestCase):
    def setUp(self):
        self.state = dict(live=False, version='V12.103', mode='maker', role='paper',
                          minutes=480, initial=5000, realized=0, observed_until=100,
                          positions={'TEST': dict(entry=10, mark=11, qty=2, amount=20, funding=.50)},
                          pending={'OTHER': dict(amount=10)}, cash=4979.496, free=4969.494,
                          equity=5001.4806, net=1.4806)

    def test_only_filled_inventory_contributes_to_equity(self):
        opened = snapshot(self.state)
        self.assertEqual(len(opened), 1)
        self.assertAlmostEqual(opened[0]['netPnlUSDT'], 1.4806)
        self.assertEqual(opened[0]['status'], 'bei Stopp offen')

    def test_non_paper_and_mismatch_fail(self):
        for fault in (dict(live=True), dict(role='other'), dict(equity=5000), dict(free=4979.496)):
            with self.assertRaises(ValueError):
                snapshot(dict(self.state, **fault))

    def test_missing_mark_and_reservation_overlap_fail(self):
        self.assertRaises(ValueError, snapshot, dict(self.state, pending={'TEST': {'amount': 10}}))
        self.state['positions']['TEST']['mark'] = 0
        self.assertRaises(ValueError, snapshot, self.state)


if __name__ == '__main__':
    unittest.main()
