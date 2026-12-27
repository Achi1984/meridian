import unittest
from pathlib import Path
from check import check, blob, LIMIT


class Checks(unittest.TestCase):
    def setUp(self):
        self.r = dict(start_ms=1, observed_ms=2, role='paper', health='fresh',
                      family='single', initial_usdt=1000, equity_usdt=999,
                      total_net_usdt=-1, closed=1, open=0, reported_cost_usdt=None,
                      reported_funding_usdt=None)
        self.x = dict(start=1, observed_until=2, live=False, initial=1000,
                      equity=999, net=-1, closed=1, position=None)

    def test_missing_is_unknown(self):
        self.assertIn('Kosten nicht aufgeschlüsselt', check(self.r, self.x, 3))

    def test_bad_values(self):
        for key, bad in [('total_net_usdt', -2), ('equity_usdt', float('nan')),
                         ('initial_usdt', True), ('open', 1), ('closed', -1),
                         ('reported_cost_usdt', 0), ('observed_ms', 4)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                check(self.r | {key:bad}, self.x, 3)

    def test_lock(self):
        with self.assertRaises(ValueError):
            check(self.r, self.x, LIMIT)

    def test_mode(self):
        for change in (dict(live=True), dict(halted=True), dict(net=0)):
            with self.assertRaises(ValueError):
                check(self.r, self.x | change, 3)

    def test_partial(self):
        r = self.r | dict(role='legacy', covered_closed=0, warnings=[])
        with self.assertRaises(ValueError):
            check(r, {}, 3)
        self.assertIn('Funding lückenhaft', check(r | dict(total_net_usdt=None), {}, 3))

    def test_sign(self):
        r = self.r | dict(family='mr', start_ms=1000, observed_ms=2000,
                          reported_cost_usdt=1, reported_funding_usdt=-2)
        x = self.x | dict(last=2, paper=True, closed=[dict(cost=1, funding=-2)], positions={})
        self.assertEqual(check(r, x, 3000), [])
        with self.assertRaises(ValueError):
            check(r | dict(reported_funding_usdt=2), x, 3000)

    def test_corruption(self):
        with self.assertRaises(ValueError):
            blob(Path(__file__), '0'*40)
