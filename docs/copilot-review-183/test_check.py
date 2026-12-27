import csv
import io
import unittest
from fractions import Fraction

import check


class ReviewTests(unittest.TestCase):
    def test_exact_plan_and_neighbor(self):
        n, c, p, power = check.plan()
        self.assertEqual((n, c), (202, 126))
        self.assertLessEqual(p, Fraction(1, 3560))
        self.assertGreater(check.tail(n, c - 1, 1, 2), Fraction(1, 3560))
        self.assertGreaterEqual(power, Fraction(4, 5))
        self.assertLess(check.tail(201, 126, 13, 20), Fraction(4, 5))

    def test_compare_rejects_mismatch_duplicate_and_missing(self):
        scores = ("venue,period,bp,mode,n,net\n"
                  "early,2022-23,7,183,3,1.000000\n"
                  "early,2022-23,14,183,3,2.000000\n"
                  "OKX,2024-26,7,183,3,3.000000\n"
                  "OKX,2024-26,14,183,3,4.000000\n")
        replay = ("early 7 1 2 1.0000001\n"
                  "early 14 1 2 2\nOKX 7 1 2 3\nOKX 14 1 2 4\n")
        self.assertEqual(len(check.compare(scores, replay)), 4)
        for invalid in (replay.replace("1 2 1.0000001", "1 3 1.0000001"),
                        replay.replace("1.0000001", "1.0000006"),
                        replay + "OKX 14 1 2 4\n",
                        replay.replace("OKX 14 1 2 4\n", "")):
            with self.assertRaises((ValueError, KeyError)):
                check.compare(scores, invalid)
        with self.assertRaises(ValueError):
            check.compare(scores + "OKX,2024-26,14,183,3,4\n", replay)

    def test_definition_source_identity_and_duplicates(self):
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["definition", "commit", "file", "row"])
        for i in range(178):
            writer.writerow([f"M13/id{i}", "abc", "scripts/m13/registry/registry.csv", i + 1])
        source = "id\n" + "".join(f"id{i}\n" for i in range(178))
        load = lambda commit, path: source
        self.assertEqual(check.check_definitions(output.getvalue(), load), (178, 1))
        with self.assertRaises(ValueError):
            check.check_definitions(output.getvalue().replace("M13/id1,", "M13/wrong,"), load)
        with self.assertRaises(ValueError):
            check.check_definitions(output.getvalue().replace("M13/id1,", "M13/id0,"), load)

    def test_binding_fails_closed(self):
        source = """
def runs():
    sat = study185.route(dict(long=within(long), sideways=within(side)), slow, fast, 183)
def analyze():
    def ledger(rows, mode='algo_long'):
        return core.ledger(dict(algo=algo, long=rows), changes, bp, mode, dummy, False)
    books = {'183': ledger(sat)}
"""
        check.check_binding(source)
        with self.assertRaises(ValueError):
            check.check_binding(source.replace("dummy, False", "dummy, True"))
        with self.assertRaises(ValueError):
            check.check_binding(source.replace("'183': ledger(sat)", "'194': ledger(sat)"))
        with self.assertRaises(ValueError):
            check.check_binding(source.replace("mode='algo_long'", "mode='long'"))


if __name__ == "__main__":
    unittest.main()
