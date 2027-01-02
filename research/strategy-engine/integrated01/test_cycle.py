from dataclasses import replace
from pathlib import Path
import sqlite3
import tempfile
import unittest

from cycle import DAY, WINDOW, Snapshot, decide, record
from replay import minute, windows, verified

NOW = 20000 * DAY
ROWS = [(NOW-(WINDOW-i)*DAY, 100, 1440) for i in range(WINDOW)]
SNAP = Snapshot(ROWS, NOW, verified=True)


def shaped(prices):
    return replace(SNAP, rows=[(d, p, n) for (d, _, n), p in zip(ROWS, prices, strict=True)])


class Cycles(unittest.TestCase):
    def blocked(self, snap, when=NOW):
        result = decide(snap, when)
        self.assertNotEqual(result.status, "observed")
        self.assertIsNone(result.phase)
        self.assertEqual(result.action, "BLOCK_NEW_ENTRIES")

    def test_clock_and_confirmation(self):
        for cutoff in [NOW-1, NOW+DAY, NOW*1000, True, float('nan'), 0]:
            self.blocked(SNAP, cutoff)
        for override in [dict(known_at=NOW+1), dict(known_at=NOW-1),
                         dict(source='ETHUSDT-spot'), dict(verified=False), dict(verified=1)]:
            self.blocked(replace(SNAP, **override))
        self.assertEqual(decide(SNAP, NOW+DAY-1), decide(SNAP, NOW))

    def test_corruption(self):
        for rows in [ROWS[:-1], ROWS[1:]+[ROWS[-1]], ROWS[::-1], ROWS+[ROWS[-1]]]:
            self.blocked(replace(SNAP, rows=rows))
        for i in (0, 100, 227):
            for j, v in [(0, ROWS[i][0]+1), (0, ROWS[i][0]*1000), (1, 0), (1, True),
                         (1, -1), (1, 1.0), (1, None), (2, 1439), (2, 1441)]:
                bad = list(ROWS[i])
                bad[j] = v
                self.blocked(replace(SNAP, rows=ROWS[:i]+[tuple(bad)]+ROWS[i+1:]))

    def test_causal_prefix(self):
        extended = ROWS + [(NOW, 10000000, 1440)]
        snap, cut = next(windows(extended))
        self.assertEqual(decide(snap, cut), decide(SNAP, NOW))
        self.blocked(replace(SNAP, rows=extended[1:]))

    def test_direction(self):
        for prices, label in [(list(range(100, 328)), 'up'), (list(range(400, 172, -1)), 'down'),
                              ([120]*28+[100]*199+[105], 'recovery'),
                              ([80]*28+[100]*199+[95], 'correction')]:
            result = decide(shaped(prices), NOW)
            self.assertEqual(result.phase, label)
            self.assertEqual(result.action, 'BLOCK_NEW_ENTRIES')

    def test_boundaries(self):
        self.assertEqual(decide(SNAP, NOW).base, 'unten-')
        self.assertEqual(decide(SNAP, NOW).phase, 'range')
        self.assertEqual(decide(shaped([100]*227+[90]), NOW).phase, 'stress')
        self.assertNotEqual(decide(shaped([100]*227+[91]), NOW).phase, 'stress')
        self.assertEqual(decide(shaped([100]*226+[103,101]), NOW).phase, 'range')
        self.assertNotEqual(decide(shaped([100]*226+[103,102]), NOW).phase, 'range')
        self.assertEqual(decide(shaped([90]*226+[100,90]), NOW).phase, 'stress')

    def test_restart_and_revision(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'archive.db'
            db = sqlite3.connect(path)
            before = record(db, SNAP, NOW)
            db.close()
            db = sqlite3.connect(path)
            try:
                self.assertEqual(record(db, SNAP, NOW+60), before)
                self.assertEqual(record(db, shaped([100]*227+[120]), NOW).status,
                                 "conflicting_history")
                self.assertEqual(record(db, SNAP, NOW+DAY).status, "unavailable")
                self.assertEqual(db.execute("SELECT COUNT(*) FROM cycles").fetchone()[0], 1)
                self.assertEqual(record(db, SNAP, NOW), before)
            finally:
                db.close()

    def test_manifest(self):
        with self.assertRaises(ValueError):
            verified(Path(__file__), '0'*64)

    def test_bad_minutes(self):
        for unit in (1000, 1000000):
            line = f'0,1.00000000,1.02000000,0.99000000,1.01000000,2.00000000,{60*unit-1},2,1,1,1,0'.encode()
            self.assertEqual(minute(line, 0, unit), 101)
            for bad in [line[:-3], line.replace(b'1.02', b'1.00'), line.replace(b'1.01', b'1.011'),
                        line.replace(b'2.00000000', b'0.00000000'), line.replace(b'0.99', b'NaN'),
                        line.replace(b',2,1,1,1,0', b',2,0,1,1,0')]:
                with self.assertRaises(ValueError):
                    minute(bad, 0, unit)
            with self.assertRaises(ValueError):
                minute(line, 60*unit, unit)


class Integration(unittest.TestCase):
    def test_registered_replay(self):
        import json
        from replay import ROOT, fixtures, replay
        rows, expected = fixtures()
        self.assertEqual(replay(rows, expected), json.loads((ROOT/'result.json').read_text()))
        self.assertEqual(len(expected), 63)

    def test_reference_mismatch(self):
        from replay import fixtures, replay
        rows, expected = fixtures()
        expected[next(iter(expected))] = "changed"
        with self.assertRaisesRegex(ValueError, "ME mismatch"):
            replay(rows, expected)


if __name__ == '__main__':
    unittest.main()
