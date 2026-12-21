import unittest

from verify_pairs import BAR, verify


def arms(i=0, idea='lag'):
    return [dict(idea=idea, i=i, delay=d, reverse=r, side=s,
                 net=-1.4, stress=-2.8, mfe=20 if s == 1 else 10,
                 mae=-10 if s == 1 else -20)
            for d in range(3) for r, s in ((False, 1), (True, -1))]


class VerifyPairsTest(unittest.TestCase):
    def setUp(self):
        self.bars = [dict(time=i*BAR, open=100, high=102, low=99) for i in range(12)]

    def test_settlement_and_excursions(self):
        rows = arms()
        for row in rows:
            row['net'] -= row['side']
            row['stress'] -= row['side']
        self.bars[6].update(open=110, low=70, high=140)
        for row in rows[-2:]:
            row['net'] = 99 * row['side'] - 1.47
            row['stress'] = 99 * row['side'] - 2.94
        self.assertTrue(verify(self.bars, {0: .02, 4*BAR: .001}, reversed(rows)))

    def test_completeness_and_overlap(self):
        self.assertTrue(verify(self.bars, {}, arms()+arms(4)))
        for rows in (arms()[:-1], arms()+arms(), arms()+arms(3)):
            with self.assertRaises(ValueError):
                verify(self.bars, {}, rows)

    def test_invalid_values(self):
        for key, value in [('net', float('nan')), ('side', -1), ('mfe', 19),
                           ('mae', 10), ('stress', -1), ('delay', -1),
                           ('reverse', 0), ('i', 11)]:
            rows = arms()
            rows[0][key] = value
            with self.assertRaises(ValueError):
                verify(self.bars, {}, rows)

    def test_inconsistent_side_across_delays(self):
        rows = arms()
        rows[0]['reverse'], rows[1]['reverse'] = True, False
        with self.assertRaises(ValueError):
            verify(self.bars, {}, rows)
