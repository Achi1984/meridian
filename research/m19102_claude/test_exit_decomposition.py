import math
import unittest

from exit_decomposition import LIMIT_MS, decompose_exit

E = 1_000_000


def snap(**k):
    d = dict(last=E, quote=E - 500, b=9.0, a=11.0)
    d.update(k)
    return d


def run(snaps=None, **k):
    args = dict(q=100, R=10.0, P=10.5, F=8.5, exit=E, reference_time=E - 60000)
    args.update(k)
    return decompose_exit(snapshots=[snap()] if snaps is None else snaps, **args)


class T(unittest.TestCase):
    def test_werte_vorzeichen_summe(self):
        r = run()
        self.assertAlmostEqual(r["horizont"], 50)    # 100*(0.5)
        self.assertAlmostEqual(r["bewegung"], -50)   # m=10
        self.assertAlmostEqual(r["spread"], -100)    # 9-10
        self.assertAlmostEqual(r["tiefe"], -50)      # 8.5-9
        self.assertAlmostEqual(r["summe"], -150)
        self.assertAlmostEqual(r["horizont"] + r["bewegung"] + r["spread"] + r["tiefe"], r["summe"])

    def test_positive_tiefe_moeglich(self):
        self.assertGreater(run(F=9.5)["tiefe"], 0)

    def test_fehlend(self):
        for s in ([], None, [snap(last=E - 1)]):
            with self.assertRaises(ValueError):
                run(s if s is not None else [])

    def test_doppelt(self):
        with self.assertRaises(ValueError):
            run([snap(), snap(quote=E - 1)])

    def test_veraltet(self):
        run([snap(quote=E - 10000)])
        for q in (E - 10001, E + 1):
            with self.assertRaises(ValueError):
                run([snap(quote=q)])

    def test_buch_ungueltig(self):
        for kw in (dict(b=11.0), dict(b=12.0), dict(b=0), dict(b=-1), dict(a=math.nan),
                   dict(a=math.inf), dict(b=None)):
            with self.assertRaises(ValueError, msg=kw):
                run([snap(**kw)])

    def test_preise_menge(self):
        for kw in (dict(q=0), dict(q=-1), dict(R=0), dict(P=-1), dict(F=math.nan), dict(F=0), dict(q=math.inf)):
            with self.assertRaises(ValueError, msg=kw):
                run(**kw)

    def test_jahresgrenze(self):
        self.assertEqual(LIMIT_MS, 1798758000000)  # 2027-01-01 00:00 CET
        last = LIMIT_MS - 1
        r = run([snap(last=last, quote=last)], exit=last, reference_time=0)
        self.assertAlmostEqual(r["summe"], -150)
        for kw in (dict(exit=LIMIT_MS), dict(reference_time=LIMIT_MS), dict(reference_time=-1),
                   dict(exit_time_planned=LIMIT_MS)):
            with self.assertRaises(ValueError, msg=kw):
                run([snap(last=kw.get("exit", E))], **kw)
        with self.assertRaises(ValueError):
            run([snap(last=E, quote=-1)])


if __name__ == "__main__":
    unittest.main()
