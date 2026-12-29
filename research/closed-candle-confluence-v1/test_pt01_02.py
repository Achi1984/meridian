import json
import unittest
from dataclasses import replace
from test_closed_candle_confluence import fixture, VENUE, INSTRUMENT
from closed_candle_confluence import CUTOFF_MS, DAY_MS
from pt01_02 import Opportunity, Quote, compare, ARMS, HOLD_MS, LATENCY_MS


def case(side=1, score_pass=True, move=2., shift=0, funding=-.1):
    rows=fixture(side=side)
    if not score_pass:
        r=rows[-1]
        # Break remains valid; volume fails and directional body fails.
        rows[-1]=replace(r,open=r.close,base_volume=100.)
    rows=tuple(replace(r,start_ms=r.start_ms+shift,end_ms=r.end_ms+shift,available_ms=r.available_ms+shift) for r in rows)
    decision=rows[-1].available_ms
    q1=Quote(VENUE,INSTRUMENT,decision+LATENCY_MS+1,99.99,100.01,100.,100.)
    x=100+side*move
    q2=Quote(VENUE,INSTRUMENT,q1.available_ms+HOLD_MS+1,x-.01,x+.01,100.,100.)
    return Opportunity(rows,decision,VENUE,INSTRUMENT,(q1,q2),funding)


class ComparisonTests(unittest.TestCase):
    def test_equal_trade_when_all_factors_pass(self):
        r=compare([case()],data_kind='synthetic')
        self.assertEqual(r['status'],'SYNTHETIC_ONLY')
        self.assertEqual(len(r['arms']),6)
        self.assertTrue(all(v['trades']==1 for v in r['arms'].values()))
        self.assertTrue(all(v==0 for v in r['paired_deltas'].values()))
        self.assertFalse(r['execution_authorized']); self.assertIsNone(r['portfolio_drawdown'])
        json.dumps(r,allow_nan=False)

    def test_drop_fixed_non_bos_factor(self):
        r=compare([case(score_pass=False)],data_kind='synthetic')
        self.assertEqual(r['arms']['BOS']['trades'],1)
        self.assertEqual(r['arms']['SCORE']['trades'],0)
        self.assertEqual(r['arms']['NO_RELATIVE_VOLUME']['trades'],1)
        self.assertEqual(r['arms']['NO_DIRECTIONAL_BODY']['trades'],1)
        self.assertEqual(r['arms']['NO_EMA_ALIGNMENT']['trades'],0)
        self.assertEqual(r['arms']['NO_VWAP_ALIGNMENT']['trades'],0)
        self.assertEqual(r['arms']['SCORE']['net_per_opportunity'],0)
        self.assertIsNone(r['arms']['SCORE']['net_per_trade'])

    def test_filter_loss_and_winner_no_selection(self):
        r=compare([case(score_pass=False,move=3,shift=-DAY_MS),case(score_pass=False,move=-1)],data_kind='synthetic')
        self.assertEqual(r['arms']['BOS']['trades'],2);self.assertEqual(r['arms']['SCORE']['skips'],2)
        self.assertLess(r['paired_deltas']['SCORE'],0) # discarded good and bad, not guaranteed gain

    def test_short_mirror_costs(self):
        r=compare([case(1),case(-1,shift=-DAY_MS)],data_kind='synthetic')
        self.assertEqual(r['by_side']['SHORT']['BOS']['trades'],1)
        for row in r['rows']:
            f=row['fills']; self.assertAlmostEqual(f['gross_mid_pnl'],2.)
            self.assertAlmostEqual(f['net'],f['gross_mid_pnl']-f['friction']-.1)
            self.assertLess(f['net_2x'],f['net'])
            self.assertEqual(f['qty'],1)

    def test_late_quote_and_funding_are_not_skip(self):
        c=case(score_pass=False)
        for bad in [replace(c,quotes=()),replace(c,quotes=None),replace(c,quotes=42),replace(c,funding_cashflow=None),replace(c,quotes=(replace(c.quotes[0],available_ms=c.decision_ms+LATENCY_MS),c.quotes[1]))]:
            r=compare([case(shift=-DAY_MS),bad],data_kind='synthetic')
            self.assertEqual(r['status'],'INSUFFICIENT_EVIDENCE');self.assertIsNone(r['arms'])
            self.assertEqual(len(r['excluded']),1)

    def test_depth_and_mixed_quote_rejected(self):
        c=case()
        for q in [replace(c.quotes[0],ask_qty=.01),replace(c.quotes[0],instrument='ETH-USDT-SWAP'),replace(c.quotes[0],bid=101)]:
            self.assertIsNone(compare([replace(c,quotes=(q,c.quotes[1]))],data_kind='synthetic')['arms'])

    def test_duplicate_and_invalid_features_block(self):
        c=case()
        self.assertIsNone(compare([c,c],data_kind='synthetic')['arms'])
        bad=replace(c,candles=c.candles[:-1]+(replace(c.candles[-1],final=False),))
        self.assertIsNone(compare([bad],data_kind='synthetic')['arms'])

    def test_non_bos_is_not_opportunity(self):
        c=case();r=c.candles[-1]; p=c.candles[-2].close
        c=replace(c,candles=c.candles[:-1]+(replace(r,open=p,close=p,high=p+.05,low=p-.05),),quotes=(),funding_cashflow=None)
        report=compare([c],data_kind='synthetic');self.assertEqual(report['valid_non_bos'],1);self.assertIsNone(report['arms'])

    def test_same_stress_subset(self):
        cases=[case(move=i-2,shift=-7*i*DAY_MS) for i in range(7)]
        r=compare(cases,data_kind='synthetic')
        for s in r['stress'].values():
            self.assertEqual(len(s['removed_ids']),5)
            self.assertTrue(all(v['opportunities']==2 for v in s['arms'].values()))
        self.assertEqual(compare([case()],data_kind='synthetic')['stress']['without_best_5_bos_trades']['status'],'INSUFFICIENT_SAMPLE')

    def test_jan_boundary_and_realdata(self):
        c=case()
        self.assertIsNone(compare([replace(c,decision_ms=CUTOFF_MS)],data_kind='synthetic')['arms'])
        with self.assertRaises(ValueError): compare([c],data_kind='historical')


if __name__=='__main__': unittest.main()
