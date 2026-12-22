from unittest import TestCase
from report import calendar
from prices import stamp,settlements
from datetime import datetime,timezone


class Sources(TestCase):
    def test_calendar(self):
        rows=calendar()
        self.assertEqual(len(rows),220)
        self.assertNotIn(('2020-03-15','FED'),rows)
        for key,h in [(('2024-07-11','CPI'),12),(('2026-01-28','FED'),19),
                      (('2026-11-06','NFP'),13)]:
            self.assertEqual(datetime.fromtimestamp(stamp(rows[key]),timezone.utc).hour,h)

    def test_settlements(self):
        history=[(0,8,0),(28800,8,.01),(57600,8,0)]
        self.assertIsNone(settlements(22000,history[::2],{}))
        self.assertEqual(settlements(22000,history,{28800:[200]}),[[6800/60,.01,200]])
        self.assertEqual(settlements(3600,history,{}),[])
