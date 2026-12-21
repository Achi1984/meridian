from unittest import TestCase
from unittest.mock import patch
from panel102 import BAR, START, END, TEST, CORE, HOUR, universe, gaps, market


class Panel(TestCase):
    def test_calendar(self):
        self.assertEqual((END-START)//BAR,35232)
        self.assertEqual((TEST-START)//BAR,192)
        cohort=universe()
        self.assertEqual(len(cohort),50)
        self.assertTrue(set(CORE)<={c for _,c,_ in cohort})

    def test_cadence(self):
        h=HOUR
        self.assertEqual(gaps({0:4,8*h:4,12*h:4},0,16*h),[4*h])
        self.assertEqual(gaps({0:8,8*h:8,12*h:4},0,16*h),[])
        self.assertEqual(gaps({0:4,4*h:4,8*h:8},0,16*h),[])
        self.assertEqual(gaps({0:8,8*h:8},0,24*h),[16*h])
        with self.assertRaises(ValueError):
            gaps({4*h:4},0,8*h)

    def test_cross_year(self):
        with patch('panel102.rows',return_value=[]) as rows:
            with self.assertRaises(ValueError):
                market('PEPE')
        self.assertEqual(len(rows.call_args_list),26)
        self.assertTrue(rows.call_args_list[0].args[0].endswith('1000PEPEUSDT-15m-2025-11.zip'))
        self.assertTrue(rows.call_args_list[-1].args[0].endswith('1000PEPEUSDT-fundingRate-2026-11.zip'))
