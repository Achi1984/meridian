import unittest
from risk320 import read, samples, account


class Audit(unittest.TestCase):
    def setUp(self):
        self.events = read('../btc81-90/events90.csv')
        self.oi = read('../btc91-100/signals.csv')
        self.port = read('../btc81-90/portfolios.csv')

    def data(self):
        return samples(self.events, self.oi, self.port)

    def test_calendar(self):
        self.oi.pop()
        with self.assertRaises(ValueError):
            self.data()

    def test_duplicate(self):
        self.oi.append(self.oi[0])
        with self.assertRaises(ValueError):
            self.data()

    def test_unknown(self):
        self.oi[-1]['rising'] = ''
        with self.assertRaises(ValueError):
            self.data()

    def test_side(self):
        self.oi[-1]['side'] = '0'
        with self.assertRaises(ValueError):
            self.data()

    def test_old_flag_unused(self):
        baseline = self.data()
        for row in self.events + self.port:
            row['confirmed'] = 'unused'
        self.assertEqual(self.data(), baseline)

    def test_causality(self):
        data = self.data()
        rows = account(data, 'confirmed', 11)[1]
        taken = next(i for i, r in enumerate(rows) if r['margin'])
        data[taken-len(rows)][3][11]['hold'] = .99
        changed = account(data, 'confirmed', 11)[1]
        self.assertEqual(rows[:taken], changed[:taken])
        self.assertEqual(rows[taken]['margin'], changed[taken]['margin'])
        self.assertNotEqual(rows[taken]['pnl'], changed[taken]['pnl'])

    def test_cap(self):
        for bp in (11, 22):
            for arm in ('hold', 'confirmed'):
                nav = 1000
                total, rows = account(self.data(), arm, bp)
                self.assertEqual(len(rows), 37)
                for r in rows:
                    self.assertTrue(0 <= r['margin'] <= .01*nav + 1e-9)
                    self.assertAlmostEqual(r['notional'], 3*r['margin'])
                    nav += r['pnl']
                self.assertAlmostEqual(nav, total['end_usdt'])
