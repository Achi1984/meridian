"""Offline drills against the actual WT240 recorder schema."""
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'wt240')]
import collector
import ops270 as ops


class Operations(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.src = self.root / 'live ?.db'
        self.snap = self.root / 'cold.db'
        self.new = self.root / 'recovered.db'
        self.start = 100 * collector.BAR
        self.last = self.start + collector.BAR + 9000

    def populate(self, db):
        with db:
            db.executemany('INSERT INTO heartbeat VALUES(?,?,?)',
                           [('s1', t, t-100) for t in range(self.start, self.last+1, 1000)])
            raw = json.dumps(dict(stream='solusdt@forceOrder', data=dict(
                e='forceOrder', E=self.last, o=dict(
                    s='SOLUSDT', T=self.last, X='FILLED', ap='135.02', z='5.08', S='BUY'))))
            collector.ingest(db, 's1', self.last+1, raw)
            db.execute("INSERT INTO log VALUES('s1',?,'open','')", (self.start,))

    def test_health_live_read_only(self):
        with collector.archive(self.src) as db:
            self.populate(db)
            version = db.execute('pragma data_version').fetchone()
            status = ops.health(self.src, self.last+3000, 0)
            self.assertTrue(status['ok'])
            self.assertEqual(status['start_ms'], self.start)
            self.assertEqual(db.execute('pragma data_version').fetchone(), version)
            with ops.reader(self.src) as r:
                with self.assertRaises(sqlite3.OperationalError):
                    r.execute('delete from events')

    def test_startup_stale_future_disk(self):
        with collector.archive(self.src) as db:
            self.assertEqual(ops.health(self.src, self.last, 0)['issues'], ['empty'])
            with db:
                db.execute("insert into heartbeat values('s1',?,?)", (self.last,self.last))
            for t in (self.last+3001, self.last-1):
                self.assertEqual(set(ops.health(self.src, t, 10**20)['issues']),
                                 {'stale_or_future','insufficient_history','low_space'})

    def test_gap_in_either_clock_or_session(self):
        queries = ("UPDATE heartbeat SET session='s2' WHERE rowid=5",
                   "UPDATE heartbeat SET exchange_ms=exchange_ms-3000 WHERE rowid=5",
                   'DELETE FROM heartbeat WHERE rowid BETWEEN 5 AND 7')
        for i, sql in enumerate(queries):
            path = self.root / f'gap-{i}.db'
            with self.subTest(sql=sql), collector.archive(path) as db:
                self.populate(db)
                db.execute(sql)
                db.commit()
                self.assertIn('gap', ops.health(path, self.last, 0)['issues'])

    def test_wal_snapshot_and_reopen(self):
        with collector.archive(self.src) as db:
            self.populate(db)
            self.assertGreater(Path(str(self.src)+'-wal').stat().st_size, 0)
            result = ops.backup(self.src, self.snap, 0)
            self.assertEqual(result['rows'], {'heartbeat':910, 'log':1, 'events':1})
            self.assertEqual(self.snap.stat().st_mode & 0o777, 0o600)
            with db:
                db.execute("INSERT INTO heartbeat VALUES('s2',?,?)", (self.last+1,self.last+1))
            self.assertEqual(ops.verify(self.snap, result['sha256']), result)
            self.assertEqual(ops.restore(self.snap, self.new, result['sha256'], 0), result)
            with collector.archive(self.new) as new:
                self.assertEqual(collector.status(new)['beats'], 910)
                self.assertEqual(new.execute('select * from events').fetchall(),
                                 db.execute('select * from events').fetchall())
                with new:
                    new.execute("INSERT INTO heartbeat VALUES('recovered',?,?)",
                                (self.last+2000,self.last+2000))
                self.assertIn('gap', ops.health(self.new, self.last+2000, 0)['issues'])
            self.assertEqual(ops.verify(self.snap, result['sha256']), result)

    def test_reject_corrupt_or_unexpected_database(self):
        with collector.archive(self.src):
            sha = ops.backup(self.src, self.snap, 0)['sha256']
        self.snap.write_bytes(self.snap.read_bytes()[:100])
        with self.assertRaises(ValueError):
            ops.restore(self.snap, self.new, sha, 0)
        self.assertFalse(self.new.exists())
        wrong = self.root / 'other.db'
        sqlite3.connect(wrong).close()
        with self.assertRaises(ValueError):
            ops.restore(wrong, self.new, ops.digest(wrong), 0)
        self.assertFalse(self.new.exists())

    def test_reject_overwrite_sidecars_and_low_disk(self):
        with collector.archive(self.src):
            self.assertRaises(OSError, ops.backup, self.src, self.snap, 10**20)
            self.assertFalse(self.snap.exists())
            sha = ops.backup(self.src, self.snap, 0)['sha256']
            self.assertRaises(FileExistsError, ops.backup, self.src, self.snap, 0)
            self.new.write_text('preserve')
            self.assertRaises(FileExistsError, ops.restore, self.snap, self.new, sha, 0)
            self.assertEqual(self.new.read_text(), 'preserve')
            for tail in ('-wal','-shm','-journal','.lock'):
                target = self.root / ('x'+tail+'.db')
                Path(str(target)+tail).touch()
                self.assertRaises(FileExistsError, ops.restore, self.snap, target, sha, 0)
                self.assertFalse(target.exists())

    def test_missing_source_and_exit_codes(self):
        def probe():
            return subprocess.run([sys.executable, HERE/'ops270.py', 'health', self.src],
                                  capture_output=True, text=True)
        self.assertEqual(probe().returncode, 2)
        self.assertFalse(self.src.exists())
        with collector.archive(self.src):
            result = probe()
            self.assertEqual(result.returncode, 1)
            self.assertIn('empty', json.loads(result.stdout)['issues'])

    def test_snapshot_cannot_be_its_own_wal(self):
        with collector.archive(self.src):
            sha = ops.backup(self.src, self.snap, 0)['sha256']
        wal = Path(str(self.snap)+'-wal')
        self.assertRaises(FileExistsError, ops.restore, self.snap, wal, sha, 0)
        self.assertFalse(wal.exists())


if __name__ == '__main__':
    unittest.main()
