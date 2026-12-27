import csv
from pathlib import Path
import tempfile
import unittest
import venue as v


class VenueTest(unittest.TestCase):
    def test_calendar(self):
        for t in (v.FIRST-v.DAY+v.Q,v.FIRST,v.END-v.DAY+v.Q):
            with self.assertRaises(ValueError):
                v.price_again([(t,t+v.DAY,0,0,'ETH')],{})

    def test_match(self):
        v.same([(10,1.0)],[(10,1.00000001)])
        for rows in ([],[(11,1)],[(10,1.01)]):
            with self.assertRaises(ValueError):
                v.same([(10,1)],rows)

    def test_weekly(self):
        rows=[(v.FIRST+7*v.DAY*i,p) for i,p in enumerate([10,8,7,5,4,1,-2])]
        self.assertEqual(v.score(rows), (33,-1))
        self.assertEqual(v.score([(v.FIRST,4),(v.FIRST+v.DAY,-5)]),(-1,-1))

    def test_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            sample=Path(tmp)/'controls.json'
            sample.write_text('[]')
            with self.assertRaises(ValueError):
                v.refs(sample)

    def test_venue_table(self):
        with Path(__file__).with_name('venue.csv').open() as f:
            data=list(csv.DictReader(f))
        self.assertEqual(len(data),6)
        for bp in ('7','14'):
            group={r['venue']:r for r in data if r['bp']==bp}
            self.assertEqual(set(group),{'OKX','Binance_fixed','Binance'})
            self.assertEqual(group['OKX']['long_signals'],group['Binance_fixed']['long_signals'])
            for row in group.values():
                self.assertAlmostEqual(float(row['net'])-float(group['OKX']['net']),
                                       float(row['delta_vs_OKX']),5)
                self.assertAlmostEqual(float(row['net'])-float(row['early_net']),
                                       float(row['delta_vs_early']),5)
