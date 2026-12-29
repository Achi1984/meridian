import unittest
from unittest.mock import patch
import night


class ScopeTests(unittest.TestCase):
    def test_exact_fence(self):
        edge = 1798761600000
        start, end = night.legacy_window(edge-600001)
        self.assertEqual(end, edge-night.DAY)
        self.assertEqual(end-start, 60*night.DAY)
        for t in (edge-600000, edge-1, edge, edge+1, edge+night.DAY, 0, None, False, float('nan')):
            with self.assertRaises(ValueError):
                night.legacy_window(t)

    def test_closed_before_study_import_or_archive(self):
        with patch.object(night.time, 'time_ns', return_value=1798761600000000000), \
             patch.object(night.Path, 'read_text', side_effect=AssertionError('archive read')) as read:
            with self.assertRaisesRegex(ValueError, 'legacy research closed'):
                night.main()
            read.assert_not_called()
