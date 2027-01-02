import unittest
from unittest.mock import patch

import history as h


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.first = '2024-01-01'
        self.t = h.day(self.first) * h.DAY
        self.row = dict(start=self.t, coin='SOL', window='2024')

    def test_calendar_limits(self):
        exits = [self.t-30*h.DAY-1, self.t-30*h.DAY, self.t-1, self.t]
        self.assertEqual(h.coverage(self.t, self.first, exits), (30,2))
        self.assertEqual(h.coverage(self.t+30*h.DAY-1, self.first, exits), (1,1))
        self.assertEqual(h.coverage(self.t+30*h.DAY, self.first, exits), (0,0))

    def test_multiple_exits_and_same_day(self):
        exits = [self.t-1, self.t-1, self.t]
        self.assertEqual(h.sql_control([self.row], exits), {(self.t,'SOL'):(30,2)})

    def test_leap_day(self):
        march = h.day('2024-03-01')*h.DAY
        self.assertEqual(h.coverage(march,'2024-02-01',[march-30*h.DAY]), (1,1))

    def test_duplicate_even_if_side_changes(self):
        with self.assertRaisesRegex(ValueError,'duplicate'):
            h.validate([dict(self.row,side=1),dict(self.row,side=-1)])

    def test_december_not_in_main(self):
        with self.assertRaisesRegex(ValueError,'window'):
            h.validate([dict(self.row,start=h.day('2024-12-01')*h.DAY)])

    def test_missing_symbol_side_year(self):
        rows = [r for r in h.guide.read() if not
                (r['coin']=='SOL' and r['side']==-1 and r['window']=='2026')]
        with patch.object(h.guide,'read',return_value=rows):
            with self.assertRaisesRegex(ValueError,'unmatched raw keys'):
                h.inputs()

    def test_real_windows(self):
        report = h.run()
        self.assertEqual(sum(report['raw_mix'].values()),926)
        for tag, expected in [('PF182',(39,38,0)), ('PF184',(65,39,3))]:
            for cost in ('1','3'):
                totals = tuple(sum(segment[cost][field] for segment in report[tag].values())
                               for field in ('short_fills','short_with_other_exits','short_resized'))
                self.assertEqual(totals, expected)
