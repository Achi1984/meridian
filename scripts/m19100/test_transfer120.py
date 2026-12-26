"""Synthetic decision tests. Use python transfer120.py for the archive audit."""
from unittest import TestCase
from transfer120 import duration


class Transfer(TestCase):
    def setUp(self):
        self.b = [{'close':100+k} for k in range(34)]

    def test_control_and_no_oi(self):
        self.assertEqual(duration(self.b,0,100,None,'Control'),16)
        with self.assertRaises(ValueError):
            duration(self.b,0,100,None,'OI')
        self.assertEqual(duration(self.b,0,100,False,'Adaptive'),16)

    def test_initial_gate_strict(self):
        self.assertEqual(duration(self.b,0,115,True,'Adaptive'),16)
        self.b[15]['close'] = self.b[13]['close']
        self.assertEqual(duration(self.b,0,100,None,'OI'),16)

    def test_stop_on_first_hourly_weakness(self):
        for k in (20,24,28):
            with self.subTest(k=k):
                b = self.b.copy()
                b[k-1] = dict(close=b[k-3]['close'])
                self.assertEqual(duration(b,0,100,True,'Adaptive'),k)
                self.assertEqual(duration(b,0,100,True,'OI'),32)

    def test_entry_equality_later_allowed(self):
        self.b[17]['close'] = 99
        self.b[19]['close'] = 100
        self.assertEqual(duration(self.b,0,100,True,'Adaptive'),32)
        self.b[19]['close'] = 99.5
        self.assertEqual(duration(self.b,0,100,True,'Adaptive'),20)

    def test_decision_does_not_read_future(self):
        self.b[19]['close'] = 97
        self.assertEqual(duration(self.b[:20],0,100,True,'Adaptive'),20)
