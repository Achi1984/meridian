import csv
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import blind

class Locked(unittest.TestCase):
    def test_explicit_deny(self):
        with patch.dict(os.environ, {'APPROVED':'1','MERIDIAN_UNLOCK':'true'}), blind.simulation() as box:
            for fn in (box.ingest,box.read,box.export,box.activate,box.evaluate):
                with self.assertRaises(PermissionError):fn(approved=True)

    def test_no_freeze_override(self):
        with tempfile.TemporaryDirectory() as d:
            fake=Path(d)/'freeze-183'
            fake.mkdir()
            with patch.object(blind,'__file__',str(Path(d)/'other'/'blind.py')):
                with self.assertRaises(PermissionError):blind.require_locked()
                (fake/'freeze.json').write_text('{"state":"LOCKED"}')
                with self.assertRaises(PermissionError):blind.require_locked()

    def test_day(self):
        with blind.simulation() as box:
            self.assertEqual(len(blind.fixture()),408)
            for p in blind.fixture():box.append(p)
            box.seal()
            self.assertEqual(box.health(),dict(state='LOCKED',integrity='OK',coverage='OK',timeliness='OK'))
            with self.assertRaises(PermissionError):box.seal()

    def test_missing(self):
        with blind.simulation() as box:
            for p in blind.fixture()[1:]:box.append(p)
            self.assertEqual(box.health()['coverage'],'GAP')
            with self.assertRaises(ValueError):box.seal()

    def test_integrity(self):
        for sql in ('DELETE FROM journal','UPDATE journal SET digest=zeroblob(32)'):
            with blind.simulation() as box:
                box.append(blind.fixture()[0])
                box._db.execute(sql)
                self.assertEqual(box.health()['integrity'],'FAIL')
                with self.assertRaises(ValueError):box.seal()

    def test_asof(self):
        p=blind.fixture()[0]
        later=dict(p,version=2,published=p['stored']+1,received=p['stored']+2,stored=p['stored']+3)
        history=[p,later]
        self.assertIsNone(blind._as_of(history,p['received']))
        self.assertEqual(blind._as_of(history,later['received']),1)
        self.assertEqual(blind._as_of(history,later['stored']),2)
        with blind.simulation() as box:
            for item in history+blind.fixture()[1:]:box.append(item)
            box.seal()

    def test_nonfixture(self):
        for key,val in [('close',blind.END+1),('source','OKX'),('payload',1),('version',2)]:
            with blind.simulation() as box, self.assertRaises(ValueError):
                box.append(dict(blind.fixture()[0],**{key:val}))

    def test_inventory(self):
        with Path(__file__).with_name('sources.csv').open() as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len({r['id'] for r in rows}),10)
        self.assertTrue(all(r['access']=='blocked' and r['availability']=='unverified' for r in rows))
