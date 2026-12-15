import unittest

from btc_long_breakeven import FEE, SLIP, HOUR, paired_exit, summarize


def control(bars, first, last, raw_stop, rates=None, reason='stop'):
    qty = .25
    entry = bars[first][0]*(1+SLIP)
    exit_price = raw_stop*(1-SLIP)
    fees = qty*FEE*(entry+exit_price)
    funding = -qty*sum(bars[t][0]*v for t,v in (rates or {}).items() if first<t<=last)
    return dict(entryBar=first,exitBar=last,entry=entry,exit=exit_price,qtyBTC=qty,
                fees=fees,modeledFunding=funding,net=qty*(exit_price-entry)-fees+funding,
                exitReason=reason)


class BreakevenTest(unittest.TestCase):
    def test_completed_close_not_wick_and_floor_only_from_next_hour(self):
        bars = {0:(100,120,97,102), HOUR:(102,114,97,112), 2*HOUR:(112,113,99,104),
                3*HOUR:(104,104,89,95)}
        row = control(bars,0,3*HOUR,90)
        p = paired_exit(row,bars,{},90)
        self.assertEqual(p['armedAt'],2*HOUR)
        self.assertEqual(p['exitBar'],2*HOUR)
        self.assertAlmostEqual(p['net'],0.)
        self.assertEqual(p['reason'],'breakEvenStop')
        self.assertEqual(summarize([p])['lossesEliminated'],1)
        self.assertEqual(p['qtyBTC'],row['qtyBTC'])

    def test_gap_and_additional_settlement_are_paid_after_arming(self):
        bars = {7*HOUR:(100,114,98,112),8*HOUR:(97,112,91,104),9*HOUR:(92,94,85,91)}
        rates = {8*HOUR:.002}
        row = control(bars,7*HOUR,9*HOUR,90,rates)
        p = paired_exit(row,bars,rates,90)
        self.assertEqual(p['reason'],'breakEvenGap')
        self.assertAlmostEqual(p['exit'],97*(1-SLIP))
        self.assertAlmostEqual(p['funding'],-.25*97*.002)
        self.assertLess(p['net'],0)
        self.assertEqual(summarize([p])['lossesImproved'],1)
        self.assertEqual(summarize([p])['lossesEliminated'],0)
        with self.assertRaisesRegex(ValueError,'receipt'):
            paired_exit(row,bars,{},90)

    def test_floor_includes_funding_debited_before_trigger(self):
        bars = {7*HOUR:(100,108,97,102),8*HOUR:(102,114,97,112),
                9*HOUR:(112,113,99,104),10*HOUR:(104,106,89,95)}
        rates = {8*HOUR:.003}
        row = control(bars,7*HOUR,10*HOUR,90,rates)
        p = paired_exit(row,bars,rates,90)
        self.assertEqual(p['armedAt'],9*HOUR)
        self.assertGreater(p['breakEvenRaw'], row['entry']*(1+FEE)/((1-SLIP)*(1-FEE)))
        self.assertAlmostEqual(p['net'],0.)

    def test_stricter_original_stop_and_regime_exit_win(self):
        bars = {0:(100,116,95,115), HOUR:(115,119,99,105)}
        for raw,why in ((110,'stop'),(115,'regimeAtOpen')):
            p = paired_exit(control(bars,0,HOUR,raw,reason=why),bars,{},90)
            self.assertEqual(p['difference'],0.)
            self.assertAlmostEqual(p['exit'],raw*(1-SLIP))

    def test_missing_bar_and_forgone_winner(self):
        bars = {0:(100,116,98,115),HOUR:(114,120,98,115),2*HOUR:(128,130,119,125)}
        row = control(bars,0,2*HOUR,120)
        p = paired_exit(row,bars,{},90)
        report = summarize([p])
        self.assertEqual(report['winnersCapped'],1)
        self.assertAlmostEqual(report['cappedWinnerDeltaUSDT'],report['differenceUSDT'])
        del bars[HOUR]
        with self.assertRaisesRegex(ValueError,'unobserved'):
            paired_exit(row,bars,{},90)
