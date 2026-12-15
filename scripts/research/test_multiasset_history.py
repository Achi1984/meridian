from datetime import date, timedelta
import unittest

from multiasset_history import annual_replays
from multiasset_trend import SYMBOLS


class AnnualReplayTest(unittest.TestCase):
    def test_calendar_reset_uses_preyear_prices_for_signal(self):
        dates = [date(2019, 12, 1)+timedelta(days=n) for n in range(24)]
        dates += [date(2020, 1, 2), date(2020, 12, 31), date(2021, 1, 4)]
        market = {s: {d: (100, 100+i) for i, d in enumerate(dates)} for s in SYMBOLS}
        accounts = annual_replays(market, dates, (2020, 2021))
        previous, current = accounts['2020']['trend'], accounts['2021']['trend']
        self.assertEqual((previous['sessions'], current['sessions']), (2, 1))
        self.assertEqual(current['modeledTrades'], 3)
        self.assertAlmostEqual(current['netLiquidationUsd'], 1000/1.001*1.26*.999, places=4)
        self.assertLess(accounts['2021']['trendVolCappedDoubleCosts']['netPnlUsd'],
                        accounts['2021']['trendVolCapped']['netPnlUsd'])
        self.assertEqual(accounts['2020']['cash']['netPnlUsd'], 0)

    def test_missing_year_fails(self):
        with self.assertRaisesRegex(ValueError, '2020'):
            annual_replays({}, [], (2020,))
