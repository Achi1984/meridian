import io
import unittest
from zipfile import ZipFile

import btc_regime_year_stress as m
from btc_regime_hybrid import replay


def zipped(events):
    stream = io.BytesIO()
    rows = ['instrument_name,funding_rate,funding_time'] + [f'{s},{r},{t}' for s,r,t in events]
    with ZipFile(stream,'w') as archive:
        archive.writestr('rates.csv','\n'.join(rows))
    return stream.getvalue()


class YearStressTest(unittest.TestCase):
    def test_calendar_leap_and_end_exclusion(self):
        self.assertEqual((m.END-m.START)//m.HOUR,8784)
        self.assertEqual(m.WARMUP//m.HOUR,720)
        events = [(m.SYMBOL, .001,t+1) for t in range(m.START,m.END+1,8*m.HOUR)]
        data = zipped(events)
        rates,sources = m.funding_year(lambda ym:(data,ym))
        self.assertEqual(len(rates),1098)
        self.assertNotIn(m.END,rates)
        self.assertEqual(len(sources),12)

    def test_invalid_funding_and_missing_anchor(self):
        for row in [('BAD',0,m.START),(m.SYMBOL,float('nan'),m.START),(m.SYMBOL,0,m.START+2000)]:
            with self.assertRaises(ValueError):
                list(m.archive_rows(zipped([row])))
        with self.assertRaisesRegex(ValueError,'settlements missing'):
            m.funding_year(lambda ym:(zipped([]),ym))

    def test_identical_model_and_hours_for_directional_regimes(self):
        bars = {}
        for i in range(-720,480):
            price = 100 + (max(0,i) if i<240 else 480-i)*.3
            # Repeated pullback and confirmation sequence for both directions.
            d = (-1,2,-2,1)[i%4]
            bars[i*m.HOUR]=(price,price+max(0,d)+.2,price+min(0,d)-.2,price+d)
        rates = {i*m.HOUR:.0002 for i in range(0,480,8)}
        report = m.run(bars,rates,0,480*m.HOUR)
        reference = replay(bars,rates,0,480*m.HOUR)
        for k,a in report['accounts'].items():
            for field in ('equity','closed','maxDrawdown','balance'):
                self.assertAlmostEqual(a[field],reference['accounts'][k][field])
            self.assertAlmostEqual(sum(g['markedNetUSDT'] for g in a['regimes'].values()),a['equity']-1000)
        self.assertEqual(sum(report['regimes'].values()),480)
        self.assertGreater(report['regimes']['bull'],0)
        self.assertGreater(report['accounts']['ungated']['closed'],0)
