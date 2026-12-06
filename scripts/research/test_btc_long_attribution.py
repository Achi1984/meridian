import unittest

from btc_long_attribution import FEE, SLIP, HOUR, episode, results


def recorded(bars, exit_bar, raw_exit, reason='stop', rates=None):
    entry = bars[0][0]*(1+SLIP)
    exit_price = raw_exit*(1-SLIP)
    qty = .5
    fees = qty*FEE*(entry+exit_price)
    funding = -qty*sum(bars[t][0]*rate for t,rate in (rates or {}).items() if 0<t<=exit_bar)
    return dict(entryBar=0,exitBar=exit_bar,entry=entry,exit=exit_price,exitReason=reason,
                fees=dict(compound=fees),funding=dict(compound=funding),
                net=dict(compound=qty*(exit_price-entry)-fees+funding))


class LongAttributionTest(unittest.TestCase):
    def setUp(self):
        self.bars = {i*HOUR: (100,103,98,100) for i in range(-25,3)}
        self.bars[-25*HOUR] = (80,80,80,80)

    def test_same_bar_stop_has_no_certain_high_and_no_post_stop_low(self):
        self.bars[0] = (100,140,50,120)
        trade = recorded(self.bars,0,95)
        r = episode(trade,self.bars,{},'bull')
        self.assertEqual(r['mfeLowerPct'],0)
        self.assertGreater(r['mfeUpperPct'],39)
        self.assertLess(r['maePct'],6)
        self.assertEqual(r['pre24hReturnPct'],25)
        self.assertLess(r['netPeakLower'],0)
        self.assertGreater(r['netPeakUpper'],0)
        self.assertEqual(results([r])['positivePeakThenLossGuaranteed'],0)
        self.assertEqual(results([r])['positivePeakThenLossPossible'],1)

    def test_regime_open_and_gap_exclude_exit_bar_extremes(self):
        self.bars[0] = (100,110,97,103)
        self.bars[HOUR] = (90,150,50,140)
        for why in ['stop','regimeAtOpen']:
            rates = {0:.002,HOUR:.001}
            r = episode(recorded(self.bars,HOUR,90,why,rates),self.bars,rates,'bull')
            self.assertFalse(r['exitBarOrderAmbiguous'])
            self.assertAlmostEqual(r['mfeLowerPct'],r['mfeUpperPct'])
            self.assertAlmostEqual(r['givebackLower'],r['givebackUpper'])
            self.assertAlmostEqual(r['modeledFunding'],-.045)
            self.assertAlmostEqual(r['net'],r['grossAfterSlip']-r['fees']+r['modeledFunding'])
            self.assertGreater(r['netPeakLower'],0)

    def test_bad_receipt_fails_and_empty_distribution_unknown(self):
        tr = recorded(self.bars,HOUR,95)
        tr['funding']['compound'] = 1
        with self.assertRaises(ValueError):
            episode(tr,self.bars,{},'bull')
        self.assertIsNone(results([])['distribution']['maePct'])
