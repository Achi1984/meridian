import unittest
from unittest.mock import patch
import oi8

T = 1704067200000

class ObservationTests(unittest.TestCase):
    def test_offsets(self):
        points = {T+m*60000:i+1 for i,m in enumerate((-5,115,235,295,355,415))}
        points[T+240*60000] = 900
        with patch.object(oi8,'oi_data',return_value=points):
            self.assertEqual(oi8.series([T]), {T:[1,2,3,4,5,6]})

    def test_missing(self):
        with patch.object(oi8,'oi_data',return_value={T:1}):
            with self.assertRaises(KeyError):
                oi8.series([T])

    def test_utc_boundary(self):
        self.assertEqual(oi8.dates([T]), ['2023-12-31','2024-01-01'])

    def test_reject_before_loading(self):
        with patch.object(oi8,'oi_data') as mock:
            for times in ([], [T,T], [T+1], [oi8.END], [1798758000000]):
                with self.assertRaises(ValueError):
                    oi8.series(times)
            mock.assert_not_called()
