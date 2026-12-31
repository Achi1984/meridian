"""Synthetic cases for the rules declared in reference.py; not market evidence."""

import unittest
from decimal import Decimal as D

from reference import Instrument, Quote, Signal, SYNTHETIC_INSTRUMENTS, decide


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.signal = Signal(900, 1000)
        self.algo = SYNTHETIC_INSTRUMENTS["ALGO-USDT-SWAP"]
        self.wld = SYNTHETIC_INSTRUMENTS["WLD-USDT-SWAP"]

    def quote(self, source=1001, received=1002, bid="2", ask="3", bs="10", asks="10"):
        return Quote(source, received, D(bid), D(ask), D(bs), D(asks))

    def decide(self, quotes, **kwargs):
        args = dict(signal=self.signal, quotes=quotes, decision_ms=1010,
                    max_wait_ms=20, max_age_ms=10, instrument=self.algo,
                    side="buy", base_quantity=D("29.9"))
        args.update(kwargs)
        return decide(**args)

    def test_pre_signal_source_never_becomes_a_fill_when_received_late(self):
        self.assertEqual(self.decide([self.quote(source=999, received=1002)]).reason, "no_quote")
        self.assertEqual(self.decide([self.quote(source=950, received=990)]).reason, "no_quote")
        self.assertEqual(self.decide([self.quote(source=900, received=1002)]).reason, "no_quote")
        self.assertEqual(self.decide([self.quote(source=999, received=1000)]).reason, "no_quote")
        self.assertEqual(self.decide([self.quote(source=1000, received=1002)]).reason, "no_quote")
        self.assertEqual(self.decide([self.quote(source=1000, received=1000)]).reason, "no_quote")
        self.assertEqual(self.decide([self.quote(source=950, received=990),
                                      self.quote(source=1011, received=1012)]).reason, "no_quote")
        self.assertEqual(self.decide([]).reason, "no_quote")

    def test_first_post_signal_quote_and_no_future_lookahead(self):
        old = self.quote(source=1001, received=1002, ask="3")
        recent = self.quote(source=1005, received=1006, ask="4")
        future = self.quote(source=1011, received=1012, ask="5")
        result = self.decide([future, recent, old])
        self.assertEqual((result.reason, result.price, result.contracts), ("synthetic_fill", D("3"), D("2")))
        self.assertEqual((result.quote_source_ms, result.quote_received_ms), (1001, 1002))
        self.assertEqual(self.decide([future]).reason, "no_quote")
        self.assertEqual(self.decide([old, self.quote(source=2000, received=1012)]), result)

    def test_delay_staleness_and_inclusive_limits(self):
        delayed = self.quote(source=1001, received=1010)
        self.assertEqual(self.decide([delayed], max_age_ms=8).reason, "stale_quote")
        self.assertEqual(self.decide([delayed], max_age_ms=9, max_wait_ms=10).reason, "synthetic_fill")
        self.assertEqual(self.decide([delayed], max_wait_ms=9).reason, "wait_expired")
        self.assertEqual(self.decide([self.quote(received=1021)], decision_ms=1021).reason, "wait_expired")

    def test_first_bad_or_stale_quote_does_not_fall_back(self):
        good = self.quote(source=1006, received=1008)
        bad = self.quote(source=1005, received=1006, ask="NaN")
        stale = self.quote(source=1001, received=1007)
        self.assertEqual(self.decide([good, bad]).reason, "invalid_quote")
        self.assertEqual(self.decide([good, stale], max_age_ms=8).reason, "stale_quote")
        self.assertEqual(self.decide([good, good]).reason, "ambiguous_quote")

    def test_lot_floor_minimum_and_correct_side_liquidity(self):
        quote = self.quote(bs="2", asks="3")
        self.assertEqual(self.decide([quote], base_quantity=D("19.99")).reason, "below_minimum")
        buy = self.decide([quote], base_quantity=D("39.99"))
        self.assertEqual((buy.reason, buy.contracts, buy.price), ("synthetic_fill", D("3"), D("3")))
        self.assertEqual(self.decide([quote], side="sell", base_quantity=D("39.99")).reason,
                         "insufficient_liquidity")
        sell = self.decide([quote], side="sell", base_quantity=D("29.99"))
        self.assertEqual((sell.reason, sell.contracts, sell.price), ("synthetic_fill", D("2"), D("2")))
        wld = self.decide([quote], instrument=self.wld, base_quantity=D("0.24999"))
        self.assertEqual((wld.reason, wld.contracts), ("synthetic_fill", D("2.0")))
        self.assertEqual(self.decide([quote], instrument=self.wld, base_quantity=D("0.0999")).reason,
                         "below_minimum")

    def test_floor_never_rounds_up_at_decimal_precision_boundary(self):
        instrument = Instrument("fixture", D("1"), D("1"), D("1"))
        result = self.decide([self.quote(bs="100", asks="100")], instrument=instrument,
                             base_quantity=D("1.9999999999999999999999999999999999999999"))
        self.assertEqual(result.contracts, D("1"))

    def test_explicit_contract_multiplier_and_budget_sizing(self):
        instrument = Instrument("synthetic-multiplier", D("2"), D("0.5"), D("1"), D("3"))
        quote = self.quote(bs="10", asks="10")
        base = self.decide([quote], instrument=instrument, base_quantity=D("14.99"))
        self.assertEqual((base.reason, base.contracts), ("synthetic_fill", D("2.0")))
        buy = self.decide([quote], instrument=instrument, base_quantity=None, budget_usdt=D("44.99"))
        self.assertEqual((buy.reason, buy.contracts, buy.price), ("synthetic_fill", D("2.0"), D("3")))
        sell = self.decide([quote], instrument=instrument, side="sell",
                           base_quantity=None, budget_usdt=D("30"))
        self.assertEqual((sell.reason, sell.contracts, sell.price), ("synthetic_fill", D("2.5"), D("2")))
        self.assertEqual(self.decide([quote], instrument=instrument, base_quantity=None,
                                     budget_usdt=D("17.99")).reason, "below_minimum")
        with self.assertRaises(ValueError):
            self.decide([quote], budget_usdt=D("50"))
        with self.assertRaises(ValueError):
            self.decide([quote], base_quantity=None)

    def test_invalid_prices_and_displayed_sizes(self):
        for field in ("bid", "ask", "bs", "asks"):
            for value in ("0", "-1", "NaN", "Infinity"):
                with self.subTest(field=field, value=value):
                    self.assertEqual(self.decide([self.quote(**{field: value})]).reason, "invalid_quote")
        self.assertEqual(self.decide([self.quote(bid="4", ask="3")]).reason, "invalid_quote")
        self.assertEqual(self.decide([self.quote(bid="3", ask="3")]).reason, "synthetic_fill")

    def test_invalid_metadata_signal_and_timestamps(self):
        for value in (D("0"), D("-1"), D("NaN"), D("Infinity")):
            for field in ("ct_val", "ct_mult", "lot_sz", "min_sz"):
                metadata = dict(name="fixture", ct_val=D("1"), lot_sz=D("1"), min_sz=D("1"))
                metadata[field] = value
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    self.decide([], instrument=Instrument(**metadata))
            with self.assertRaises(ValueError):
                self.decide([], base_quantity=value)
        for signal in (Signal(1001, 1000), Signal(900, 1011), Signal(-1, 1000), Signal(True, 1000)):
            with self.subTest(signal=signal), self.assertRaises(ValueError):
                self.decide([], signal=signal)
        for kwargs in (dict(decision_ms=-1), dict(max_wait_ms=-1), dict(max_age_ms=1.5),
                       dict(side="hold")):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.decide([], **kwargs)
        with self.assertRaises(ValueError):
            self.decide([self.quote(source=1005, received=1004)])


if __name__ == "__main__":
    unittest.main()
