import unittest
from horizon import minimum
from power_check import tail
from crypto_probe import fixture,PEERS
from preflight import funding_ok

class Boundary(unittest.TestCase):
    def test_calendar_bridge(self):
        rows=fixture()
        for symbol in (*PEERS,"ALGO"):
            times=tuple(r["raw"] for r in rows if r["domain"]=="funding" and r["symbol"]==symbol)
            self.assertTrue(funding_ok(times,tuple((t,0.0) for t in times)))

    def test_horizon(self):
        for p,n,c in ((13,202,126),(12,459,267),(11,1841,995)):
            a,b,size,power=minimum(178,p)
            self.assertEqual((a,b),(n,c))
            self.assertLessEqual(size,.05/178)
            self.assertGreaterEqual(power,.80)
            self.assertAlmostEqual(size,tail(n,c,1,2))
            self.assertAlmostEqual(power,tail(n,c,p,20))
            self.assertIsNone(minimum(178,p,n-1))
