import unittest
from fit import signal,replay


class Test(unittest.TestCase):
    def setUp(self):
        self.b = [(100,101,99,100)]*60

    def test_known_at_open(self):
        for m in ['trend','breakout','momentum']:
            self.assertEqual(signal(self.b,51,m),signal(self.b[:51],51,m))

    def test_cost_and_phase(self):
        t = replay(self.b,51,60,[True]*60,'hold',.001)
        self.assertAlmostEqual(t['net'],-t['cost'])
        self.assertAlmostEqual(t['strong'],1000*(.999/1.001-1))
        self.assertEqual(t['weak'],0)

    def test_stop_gap(self):
        self.b[52] = (90,92,89,91)
        t = replay(self.b,51,53,[False]*60,'breakout',0)
        self.assertAlmostEqual(t['net'],-100)
        self.assertEqual(t['trades'],1)

    def test_entry_stop(self):
        self.b[51] = (100,110,90,105)
        t = replay(self.b,51,52,[False]*60,'breakout',0)
        self.assertAlmostEqual(t['net'],-40)
        self.assertAlmostEqual(t['dd'],4)

    def test_momentum(self):
        self.b[50] = (100,102,99,101)
        self.assertTrue(signal(self.b,51,'momentum')[0])
        self.assertFalse(signal(self.b,51,'momentum')[1])

    def test_inconsistent_high_low(self):
        from fit import envelope
        self.assertEqual(envelope(102,101,99,98),(102,102,98,98))
        with self.assertRaises(ValueError):
            envelope(2,1,3,2)
