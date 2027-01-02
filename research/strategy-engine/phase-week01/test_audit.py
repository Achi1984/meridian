import unittest
from audit import window, audit


class Sampling(unittest.TestCase):
    def test_roundtrip(self):
        self.assertEqual(window(['up']+['stress']*6+['up']), (2, 0, 1, 6))

    def test_endpoint(self):
        self.assertEqual(window(['up']*6+['stress']*2), (1, 1, 0, 0))

    def test_different(self):
        self.assertEqual(window(['up']*3+['stress']+['down']*4), (2, 1, 0, 1))

    def test_constant(self):
        self.assertEqual(window(['range']*8), (0, 0, 0, 0))

    def test_truncated(self):
        with self.assertRaises(ValueError):
            window(['down']*7)

    def test_replay(self):
        self.assertEqual(audit()['weeks'], 63)
