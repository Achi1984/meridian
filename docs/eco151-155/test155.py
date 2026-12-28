import tempfile,unittest,hashlib,json,sqlite3
from pathlib import Path
from contextlib import closing
from recovery import inspect,restore,Request
T=1797979500000
L=(3000,1500,1800,100,{'ENA':'crypto','ICP':'crypto'})
class Gate(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.db=Path(d.name)/'original.db'
        a=Request('a','1','ENA',T,1,10,100,5,1)
        self.q=dict(message='3',token='b',action='reserve',ts=T,request=Request('b','2','ICP',T,1,4,100,5,1))
        events=[dict(message='1',token='a',action='reserve',request=vars(a),ts=T),
                dict(message='2',token='a',action='entry_fill',qty=10,fee=10,ts=T)]
        self.raw=json.dumps(dict(count=2,events=events,limits=L)).encode()
        self.pin=hashlib.sha256(self.raw).hexdigest()
        restore(self.db,self.raw,self.pin,L)
    def fit(self):
        return inspect(self.db,self.raw,self.pin,L,self.q)['offline_fit']
    def test_isolated(self):
        self.assertTrue(self.fit())
        self.assertTrue(self.fit())
        self.assertFalse(inspect(self.db,self.raw,self.pin,L,self.q)['release'])
    def test_missing_charge(self):
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("DELETE FROM charges145 WHERE id='2'")
            db.commit()
        self.assertFalse(self.fit())
        dest=self.db.with_name('recovered.db')
        restore(dest,self.raw,self.pin,L)
        self.assertTrue(inspect(dest,self.raw,self.pin,L,self.q)['offline_fit'])
        self.assertFalse(self.fit())
    def test_missing_ticket(self):
        with closing(sqlite3.connect(self.db)) as db:
            db.execute('DELETE FROM orders145')
            db.commit()
        self.assertFalse(self.fit())
    def test_modified(self):
        self.raw+=b' '
        self.assertFalse(self.fit())
    def test_collision(self):
        with self.assertRaises(FileExistsError):restore(self.db,self.raw,self.pin,L)
    def test_capacity(self):
        self.q['request']=Request('b','2','ICP',T,1,5,100,5,1)
        self.assertFalse(self.fit())
    def test_broken(self):
        self.db.write_bytes(b'broken')
        self.assertFalse(self.fit())
if __name__=='__main__':unittest.main()
