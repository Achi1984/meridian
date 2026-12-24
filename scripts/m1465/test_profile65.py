import unittest
from profile65 import parse, profiles, oi_report


def fill(coin, net, funding='0', **kw):
    return dict(dict(basket='old', coin=coin, t='1735689600', amount='500',
                     net=str(net), coin_return='.06', btc='.02', eth='.07',
                     vol='.03', turnover='1000', funding=funding), **kw)


class ProfileTest(unittest.TestCase):
    def test_bins(self):
        rows = list(profiles(parse([fill('A', 15), fill('B', 1, ''), fill('C', -7),
                                   fill('D', 0)])))
        self.assertEqual([x['n'] for x in rows], [4, 2, 1, 1])
        self.assertEqual(rows[0]['funding_n'], 3)
        self.assertEqual(rows[-1]['median_excess_btc'], .04)
        self.assertEqual(rows[-1]['median_excess_eth'], -.01)
        self.assertEqual(rows[-1]['mean_per1000'], 30)

    def test_oi_coverage_and_time(self):
        groups = parse([fill('A', 15, '.01'), fill('B', 0), fill('C', -5, ''),
                        fill('D', 8, t='1735688700'), fill('E', 1),
                        fill('F', 2, basket='new')])
        obs = [(c, '1735689600', '1', v) for c,v in zip('ABCDF', '21122')]
        rows = list(oi_report(groups, obs))
        self.assertEqual([x['n'] for x in rows], [1, 0, 0, 1])
        self.assertEqual(rows[0]['coverage'], .5)
        self.assertEqual(rows[0]['oi_n'], 3)
        self.assertIsNone(rows[1]['mean_per1000'])

    def test_invalid_oi(self):
        for a,b in [('0','10'), ('10','0'), ('nan','20'), ('2','-1')]:
            rows = list(oi_report(parse([fill('A',1)]), [('A','1735689600',a,b)]))
            self.assertEqual(rows[0]['complete_n'],0)

    def test_reject(self):
        with self.assertRaises(ValueError):
            parse([fill('A', 1), fill('A', 1)])
        with self.assertRaises(ValueError):
            parse([fill('A', 1, t='1796083200')])
        with self.assertRaises(ValueError):
            parse([fill('A', 1, amount='0')])
