import unittest
from timing46 import stages


class TimingTests(unittest.TestCase):
    def test_components_across_hour(self):
        for at in (0, 900000, 1800000, 2700000):
            x = stages(at, at+1350000, at+1353000, at+1354000, at+900000)
            self.assertEqual(x['slot_ms'], at+1200000)
            self.assertEqual(sum(x[k] for k in ('structural_ms','grid_ms','slot_to_log_ms',
                                                 'log_to_command_ms')), x['wait_ms'])
            self.assertEqual(x['process_ms'],1000)
            self.assertIsNone(x['queue_ms'])
            self.assertIsNone(x['actual_fill_ms'])

    def test_nominal_is_not_trigger(self):
        x = stages(0, 988000, 990000, 991000, 900000)
        self.assertLess(x['slot_to_log_ms'],0)

    def test_invalid_times(self):
        for args in [(0,980000,989999,991000,900000), (0,999000,990000,993000,900000),
                     (0,991000,992000,991000,900000), (0,990000,991000,992000,1800000),
                     (0,990000,1890000,1891000,900000)]:
            with self.assertRaises(ValueError):
                stages(*args)
