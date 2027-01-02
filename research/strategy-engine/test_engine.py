import json
import unittest
from pathlib import Path
from engine import overlap, weeks, forward, checked, audit, load


class Audit(unittest.TestCase):
    def test_baseline(self):
        self.assertEqual(audit(load()), json.loads(Path("baseline.json").read_text()))

    def test_changed_source(self):
        with self.assertRaises(ValueError):
            checked(b"altered", "0"*64)

    def test_variants(self):
        a = dict(symbol="X", start="2025-01-01", cost="net", mode="a", delay="1")
        b = dict(a, mode="b")
        self.assertEqual(overlap([a], [a,b])["shared_events"], 1)
        for sample in ([a,a], [dict(a, symbol="Y")]):
            with self.assertRaises(ValueError):
                overlap([a], sample)

    def test_lookahead(self):
        with self.assertRaises(ValueError):
            weeks([dict(bp="7", week_end="2026-01-01", known_through="2026-01-02")])

    def test_incomplete(self):
        q = json.loads(Path("qf200.json").read_text())
        q["forward_entry_weeks"] = {"x":dict(journal_week_complete=False, eligible_effect=5)}
        self.assertEqual(forward(q)["eligible_weeks"], [])
        q["combined_return"] = 0
        with self.assertRaises(ValueError):
            forward(q)
