import csv
import io
import os
import sqlite3
import unittest
from pathlib import Path
from unittest.mock import patch

from audit import audit, parse, run

HEADER = "market,k,utc,last,signal,optional\n"
ROW = "SOL,96,2026-05-02T00:00:00+00:00,98,1,0\n"


class AuditTest(unittest.TestCase):
    def test_inclusive_chain(self):
        r = audit([(5, 6, "SOL"), (1, 3, "LINK"), (3, 5, "AVAX")])
        self.assertEqual((r["blocks"], r["cross_offset"], r["max_disjoint"]), (1, 2, 2))

    def test_adjacent(self):
        self.assertEqual(audit([(1, 1, "SOL"), (2, 2, "SOL")])["blocks"], 2)

    def test_simultaneous(self):
        r = audit([(2, 5, "SOL"), (2, 3, "AVAX"), (2, 4, "LINK")])
        self.assertEqual((r["shared_starts"], r["cross_offset"]), (1, 0))
        self.assertEqual(sum(p["equal"] for p in r["cross_market"].values()), 3)

    def test_optional(self):
        self.assertEqual(parse((HEADER + ROW.replace(",1,0", ",1,1")).encode()),
                         ([], [(98, 98, "SOL")]))

    def test_bad_rows(self):
        for bad in [ROW+ROW, ROW.replace("98", "97"), ROW.replace("02T", "03T")]:
            with self.assertRaises(ValueError):
                parse((HEADER + bad).encode())

    def test_hash(self):
        with self.assertRaises(ValueError):
            run(b"")

    def test_disagreement(self):
        with patch("audit.reference", return_value=None), self.assertRaises(ValueError):
            audit([])

    def test_source_sql(self):
        raw = Path(os.environ["LEDGER"]).read_bytes()
        result = run(raw)
        with sqlite3.connect(":memory:") as db:
            db.execute("create table w(m text,k int,e int,s int,o int)")
            db.executemany("insert into w values(?,?,?,?,?)",
                           ((x["market"], x["k"], x["last"], x["signal"], x["optional"])
                            for x in csv.DictReader(io.StringIO(raw.decode()))))
            for limit, name in enumerate(("known", "envelope")):
                n = db.execute("""
                    select count(*) from w a join w b on a.k < b.k and a.m <> b.m
                    where a.e >= b.k+2 and a.s=b.s and a.s=1 and max(a.o,b.o)<=?
                """, (limit,)).fetchone()[0]
                self.assertEqual(n, result[name]["cross_offset"])
                self.assertEqual(n, (273, 8995)[limit])
