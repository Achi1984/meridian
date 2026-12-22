from unittest import TestCase

from study120 import simulate, TEST, FIRST, DAY, FEE, MAKER, DEPTH, HOLD


class ReplayTest(TestCase):
    def setUp(self):
        self.data = {'C': ([100.]*400, [100.]*400, [99.]*400, {}, set(), [101.]*400)}
        self.phases = {TEST:'bear', TEST+DAY:'bull'}
        self.signals = {FIRST:[(-1.,'C',True)]}

    def replay(self, side='short', risk='fixed', wall=1, funding=0, bar=0, length=96):
        return simulate(self.data, self.signals, lambda *_: 0., self.phases,
                        side, risk, wall, funding, bar, FIRST, FIRST+length)

    def test_inversion_cost_and_funding(self):
        rates = self.data['C'][3]
        rates.update({FIRST:.2, FIRST+HOLD:.001, FIRST+HOLD+1:.5})
        for side, sign in [('long',1), ('short',-1)]:
            r, days, trades = self.replay(side)
            value = 200/(1-sign*DEPTH)
            self.assertEqual(trades[0]['exit_i'], FIRST+HOLD)
            self.assertAlmostEqual(r['funding'], sign*.001*value)
            self.assertAlmostEqual(r['net'], sign*(value-200)-200*MAKER-FEE*value-r['funding'])
            self.assertAlmostEqual(days[0]['equity'], 1000+r['net'])
            self.assertAlmostEqual(r['stress'], r['net']-r['cost'])

    def test_filters_use_only_earlier_settlements_and_current_phase(self):
        self.assertEqual(self.replay(side='long', bar=1)[0]['phase_blocked'], 1)
        self.assertEqual(self.replay(funding=1)[0]['funding_blocked'], 1)
        self.data['C'][3].update({FIRST-96:0., FIRST-64:0., FIRST-32:0., FIRST:-.5})
        self.assertEqual(self.replay(funding=1, bar=1)[0]['fills'], 1)
        self.data['C'][3][FIRST-32] = -.005
        self.assertEqual(self.replay(funding=1, bar=1)[0]['fills'], 0)

    def test_gap_cannot_prevent_earlier_entry(self):
        self.data['C'][4].add(FIRST+1)
        row, _, trades = self.replay()
        self.assertEqual(row['fills'], 1)
        self.assertEqual(trades[0]['reason'], 'gap')

    def test_wall_latches_and_stop_executes_on_entry_bar(self):
        self.data['C'][1][FIRST] = self.data['C'][5][FIRST] = 190.
        self.data['C'][0][FIRST+1] = self.data['C'][5][FIRST+1] = 190.
        self.signals[FIRST+96] = self.signals[FIRST]
        row, days, trades = self.replay(length=192)
        self.assertEqual(len(days), 2)
        self.assertEqual((row['fills'], row['halted'], trades[0]['reason']), (1, 1, 'halt'))
        self.assertEqual(self.replay(wall=0,length=192)[0]['fills'], 2)
        row, _, trades = self.replay(risk='adaptive')
        self.assertEqual((row['stops'], trades[0]['exit_i']), (1, FIRST))
        self.assertAlmostEqual(row['net'], -5.)

    def test_open_mark_includes_costs(self):
        r, _, trades = self.replay(length=1)
        self.assertEqual((r['open'], r['n']), (1,0))
        self.assertAlmostEqual(r['net'], trades[0]['net'])
        self.assertEqual(trades[0]['reason'], 'open')

    def test_limit_not_filled_by_touch_or_marketable_open(self):
        self.data['C'][5][FIRST] = 100*(1+DEPTH)
        self.assertEqual(self.replay()[0]['unreached'], 1)
        self.data['C'][0][FIRST] = 100*(1+DEPTH)
        self.assertEqual(self.replay()[0]['marketable'], 1)

    def test_slot_and_correlation_checks_precede_fills(self):
        self.data = {c:self.data['C'] for c in 'ABCD'}
        self.signals[FIRST] = [(-1.,c,True) for c in 'ABCD']
        self.assertEqual(self.replay()[0]['cash_blocked'], 1)
        row, _, _ = simulate(self.data, self.signals, lambda *_: .65, self.phases,
                             'short','fixed',1,0,0,FIRST,FIRST+96)
        self.assertEqual((row['fills'],row['corr_blocked']), (1,3))
