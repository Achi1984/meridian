import sqlite3
import unittest

from worker import BLOCK, LIMIT, Guard


class GuardTest(unittest.TestCase):
    def test_limit_restarts_month(self):
        with sqlite3.connect(":memory:") as db:
            guard = Guard(db)
            self.assertTrue(guard.allow("2026-12", 0))
            self.assertTrue(guard.allow("2026-12", 100))
            db.execute("UPDATE budget SET reserved=?", (LIMIT - BLOCK,))
            self.assertTrue(Guard(db).allow("2026-12", 0))
            self.assertFalse(Guard(db).allow("2026-12", 0))
            self.assertTrue(Guard(db).allow("2027-01", 0))

    def test_traffic(self):
        with sqlite3.connect(":memory:") as db:
            guard = Guard(db)
            self.assertTrue(guard.allow("2026-12", 0))
            self.assertFalse(guard.allow("2026-12", LIMIT + 1))
