import unittest
from unittest.mock import patch
import night


class ScopeTests(unittest.TestCase):
    def test_complete_days_across_year_end(self):
        edge = 1798761600000
        for now in (edge-600000, edge-1, edge, edge+1, edge+night.DAY, edge+400*night.DAY):
            start, end = night.research_window(now)
            self.assertEqual(end, now//night.DAY*night.DAY)
            self.assertEqual(end-start, 60*night.DAY)
            self.assertLessEqual(end, now)

    def test_bad_clock_before_archive_access(self):
        for t in (0, None, False, float("nan"), 1798761600, 1798761600000000):
            with self.assertRaises(ValueError):
                night.research_window(t)
        with patch.object(night.time, 'time_ns', return_value=0), patch.object(night.Path, 'read_text') as read:
            with self.assertRaisesRegex(ValueError, 'invalid clock'):
                night.main()
            read.assert_not_called()
