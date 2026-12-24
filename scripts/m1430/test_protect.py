import unittest
from protect import remaining_exit,split


class ProtectTest(unittest.TestCase):
    def setUp(self):
        self.b=[(100,101,98,100,10)]*35

    def test_strict_close_and_next_open(self):
        self.b[18]=(101,102,90,99,10)
        self.b[19]=(95,99,90,99,10)
        self.assertEqual(remaining_exit(self.b,2,True),17)
        self.assertAlmostEqual(split(self.b,{},2,17,0),-20)

    def test_unchanged(self):
        self.assertEqual(remaining_exit([],2,False),16)
        self.assertEqual(remaining_exit(self.b,2,True),32)
        self.b[32]=(101,102,90,99,10)
        self.assertEqual(remaining_exit(self.b,2,True),31)

    def test_partial_funding(self):
        rates={2:.01,18:.001,19:.001,20:.01}
        self.assertAlmostEqual(split(self.b,rates,2,17,.0007),-2.9)
        self.assertAlmostEqual(split(self.b,rates,2,16,.0014),-3.8)
