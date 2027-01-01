import gzip
import json
from pathlib import Path
import sqlite3
import tempfile
from unittest import TestCase
from unittest.mock import patch

from collector import capture
from pipeline import START, PAIRS
from test_pipeline import event


class Capture(TestCase):
    def test_write_and_archive(self):
        def fake():
            for i in range(195):
                t = START+100+i*1000
                for p in PAIRS:
                    yield t,event(p,t,i)
        with tempfile.TemporaryDirectory() as tmp, sqlite3.connect(':memory:') as db:
            db.execute('CREATE TABLE samples(minute INTEGER PRIMARY KEY,data TEXT)')
            with patch('collector.messages',fake), patch('collector.now',side_effect=[START,START+200000]):
                capture(Path(tmp), db, START+200000)
            row, = db.execute('SELECT data FROM samples').fetchall()
            self.assertEqual(json.loads(row[0])['valid'],1)
            with gzip.open(next(Path(tmp).glob('*.gz')),'rt') as raw:
                self.assertEqual(len(list(raw)),390)
