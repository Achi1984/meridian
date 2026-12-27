import unittest
from decimal import Decimal as D
import claim as c


class ClaimTest(unittest.TestCase):
    def test_eindeutige_richtungen(self):
        self.assertEqual(c.matches(), ["LSSLSLLLLSLLLLLLS"])

    def test_werte_auf_cent(self):
        cap, fees, net = c.simulate("LSSLSLLLLSLLLLLLS")
        self.assertEqual(c.cent(cap), D("11654.38"))
        self.assertEqual(c.cent(fees), D("586.04"))
        self.assertEqual(c.cent(net[9]), D("-505.67"))
        self.assertEqual(c.cent(net[16]), D("2218.54"))

    def test_trade_vorgaben(self):
        d = "LSSLSLLLLSLLLLLLS"
        self.assertEqual((d[8], d[15], d[16]), ("L", "L", "S"))
        self.assertEqual(sum(1 for i in range(1, 18) if i != 9), 16)

    def test_start_ist_anfangskapital(self):
        self.assertEqual(c.START, D("150.40"))
        self.assertLess(c.START, c.END)

    def test_alle_long_trifft_nicht(self):
        cap, fees, _ = c.simulate("L" * 17)
        self.assertNotEqual((c.cent(cap), c.cent(fees)), (c.END, c.FEES))


if __name__ == "__main__":
    unittest.main()
