import unittest
from collections import Counter
import crypto_probe as p


class CryptoProbe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = p.fixture()
        cls.first = {r["domain"]: i for i,r in reversed(list(enumerate(cls.rows)))}

    def reject(self, domain, **patch):
        i = self.first[domain]
        with self.assertRaises(ValueError):
            p.check([dict(self.rows[i], **patch)] + self.rows[:i] + self.rows[i+1:])

    def test_counts_and_order(self):
        self.assertEqual(Counter(r["domain"] for r in self.rows), dict(
            execution=480, paths=1536, funding=18, pressure=192,
            strength=96, interest=288, phase=192))
        self.assertEqual(p.check(reversed(self.rows)), "LOCKED")

    def test_gap_each_domain(self):
        for d,i in self.first.items():
            with self.subTest(domain=d), self.assertRaises(ValueError):
                p.check(self.rows[:i]+self.rows[i+1:])

    def test_bad_units(self):
        for d in self.first:
            self.reject(d, units="quoteValue")
        self.reject("pressure", clock="ms")
        self.reject("pressure", raw=p.START)
        self.reject("interest", units="sumOpenInterestValue")
        self.reject("funding", units="forecast")

    def test_extra_settlement(self):
        row = self.rows[self.first["funding"]]
        self.assertEqual(row["raw"], p.START)
        t = p.START+240*p.MINUTE
        with self.assertRaises(ValueError):
            p.check(self.rows+[dict(row,raw=t,published=t,received=t,stored=t)])

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            p.check(self.rows+[self.rows[-1]])

    def test_deadlines(self):
        for d,i in self.first.items():
            close = self.rows[i]["published"]-500
            self.reject(d, published=close-1)
            self.reject(d, received=close+499)
            self.reject(d, stored=close+5001)
            self.reject(d, published=None)
        self.assertEqual(p.check([dict(r,stored=r["published"]+4500) for r in self.rows]),"LOCKED")

    def test_nonfixture(self):
        for patch in (dict(payload="other"),dict(final=1),dict(final=False),dict(version=True),
                      dict(version=2),dict(raw=0),dict(period=True),dict(extra="x")):
            self.reject("phase", **patch)
