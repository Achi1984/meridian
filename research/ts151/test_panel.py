import unittest
import pandas as pd
from panel import prepare


class PanelTests(unittest.TestCase):
    def test_calendar(self):
        dates = pd.date_range('2000-01-01',periods=100,tz='UTC')
        bars = pd.DataFrame(dict(symbol='ALT',date=dates,tradable=1,price=10.,
            quote_volume=11e6,expected_utc=dates.astype(str)))
        events = pd.DataFrame(dict(symbol='ALT',time=dates[1:],rate=.01,mark=11.))
        out = prepare(bars,events)
        self.assertEqual(list(out.eligible[-4:]),[0,1,1,1])
        self.assertAlmostEqual(out.funding_cash.iloc[-1],.11)
        self.assertFalse(prepare(bars.assign(quote_volume=1e6),events).eligible.any())
        late = bars.copy()
        late.loc[:3,'tradable'] = 0
        self.assertFalse(prepare(late,events.iloc[4:]).eligible.any())
        for wrong in [events.iloc[:-1],events.assign(time=events.time-pd.Timedelta(hours=1))]:
            with self.assertRaises(ValueError):
                prepare(bars,wrong)
