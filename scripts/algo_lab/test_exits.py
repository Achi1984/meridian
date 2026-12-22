import unittest
from exits import simulate


class ExitTest(unittest.TestCase):
    def setUp(self):
        self.bars = [dict(time=k*900000, open=100., high=100.25, low=99.75, close=100.)
                     for k in range(24)]
        self.i = 16

    def test_fixed_funding_boundaries(self):
        rates = {self.bars[k]['time']:.001 for k in (16,20)}
        row = simulate(self.bars, rates, self.i, 'fixed')
        self.assertEqual(row['end'], 20)
        self.assertAlmostEqual(row['net'], -2.4)
        self.assertAlmostEqual(row['stress'], -3.8)
        row = simulate(self.bars, rates, self.i, 'fixed', 100.)
        self.assertAlmostEqual(row['net'], -1.9)

    def test_be_funding_and_maker(self):
        self.bars[16].update(high=101., low=95., close=100.5)
        self.bars[17].update(open=100.5,high=101.,low=99.)
        rates = {self.bars[17]['time']:.001}
        for entry in (None,100.):
            r = simulate(self.bars,rates,self.i,'be',entry)
            self.assertEqual(r['end'],17)
            self.assertAlmostEqual(r['net'],0.)
            self.assertAlmostEqual(r['funding'],1.005)
            self.assertAlmostEqual(r['stress'],-r['cost'])

    def test_no_early_stop_or_high_only(self):
        self.bars[16].update(high=105., low=90.)
        for mode in ('be','atr'):
            self.assertEqual(simulate(self.bars,{},self.i,mode)['end'],20)

    def test_gap(self):
        self.bars[16].update(high=102.,close=101.)
        self.bars[17].update(open=95.,low=94.)
        for mode in ('be','atr'):
            r=simulate(self.bars,{},self.i,mode)
            self.assertEqual(r['price'],95.)
            self.assertEqual(r['reason'],mode)

    def test_atr_uses_only_closed_bars_and_ratchets(self):
        self.bars[16].update(high=101.,close=101.)
        self.bars[17].update(open=101.,low=100.5,high=130.,close=100.6)
        self.bars[18].update(open=100.6,high=102.,low=95.)
        r = simulate(self.bars,{},self.i,'atr')
        self.assertEqual(r['end'],18)
        self.assertAlmostEqual(r['price'],101-1.5*(13*.5+1.25)/14)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            simulate(self.bars,{},self.i,'invalid')
