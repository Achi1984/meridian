import sqlite3,unittest,asyncio
import pandas as pd
from phase220 import tag
from bounded import database,monitor
from tempfile import TemporaryDirectory

class Checks(unittest.TestCase):
    def test_strict(self):
        days=pd.date_range('2021-01-01',periods=202)
        x=pd.Series([1.]*200+[2.,.5],index=days)
        ts=[days[200]+pd.Timedelta('1min'),days[201]+pd.Timedelta('1min')]
        self.assertEqual([v['warm'] for v in tag(x,ts)],[False,True])
        with self.assertRaises(ValueError):
            list(tag(x,[days[199]]))

    def test_bound(self):
        db=database(':memory:',65536)
        with self.assertRaises(sqlite3.DatabaseError):
            db.execute("INSERT INTO reports(raw) VALUES(zeroblob(100000))")
        db.close()

    def test_disconnect(self):
        def offline(*args,**kw):
            raise OSError()
        with TemporaryDirectory() as d:
            path=d+'/test.db'
            asyncio.run(monitor(path,1.1,65536,offline))
            db=database(path,65536)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM sessions WHERE status='OSError'").fetchone()[0],2)
            db.close()
