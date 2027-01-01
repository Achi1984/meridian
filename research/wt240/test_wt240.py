from unittest import TestCase
from tempfile import TemporaryDirectory
from validate import *
from collector import archive,ingest,status

def packet(t,d='SELL'):
    return json.dumps(dict(stream='solusdt@forceOrder',data=dict(e='forceOrder',E=t,
                      o=dict(s='SOLUSDT',T=t,X='FILLED',ap='123',z='2',S=d))))

class Check(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db=tmp.name+'/t.db'

    def test_persistence(self):
        with archive(self.db) as db,db:
            self.assertEqual(ingest(db,'a',START,packet(START)),'same')
        with archive(self.db) as db,db:
            self.assertEqual(ingest(db,'b',START+2,packet(START)),'duplicate')
            self.assertEqual(ingest(db,'b',START,packet(START,'BUY')),'same')
            self.assertEqual(status(db)['events'],2)
            self.assertRaises(BlockingIOError,archive(self.db).__enter__)

    def test_bad_packet(self):
        with archive(self.db) as db:
            for s in [packet(START).replace('SOL','XRP'),packet(START).replace('123','NaN'),packet(START+9999)]:
                self.assertRaises(ValueError,ingest,db,'a',START,s)
            self.assertEqual(status(db)['events'],0)

    def test_boundaries(self):
        with archive(self.db) as db:
            self.assertEqual(ingest(db,'a',START,packet(START-1)),'cross')
        self.assertFalse(signals([(START-1,START,1)],START))
        self.assertEqual(clock(START,START+BAR-1),(START,START//1000))

    def test_holes(self):
        with archive(self.db) as db:
            db.executemany('insert into heartbeat values(?,?,?)',[('a',t,t) for t in range(0,BAR+1000,1000)])
            self.assertEqual(from_recorder(db,0,BAR),[])
            db.execute("update heartbeat set session='b' where ms>=50000")
            self.assertRaises(ValueError,from_recorder,db,0,BAR)
            db.execute("update heartbeat set session='a'")
            db.execute('delete from heartbeat where ms between 5000 and 8000')
            self.assertRaises(ValueError,from_recorder,db,0,BAR)
    def test_identical_seconds(self):
        g=signals([(START+i,START+i,-1) for i in [1,2,3,2000]],START)
        self.assertFalse(cascade(g[0]))
    def test_frozen(self):
        b=[[100,100,100,100,10,9] for i in range(130)]
        b[101][5]=6
        b[102][1]=103
        btc=[x[:] for x in b]
        btc[101][3]=101
        data=dict(bars=b,btc=btc,rates={},gaps=[],oi={100:3,101:2})
        g={100:[(0,1),(1,1),(59,1)]}
        self.assertEqual(replay(g,data,0)[1][0]['status'],'tp')
        b[102][2]=98
        self.assertEqual(replay(g,data,0)[1][0]['status'],'sl')
        btc[101][3]=100
        self.assertEqual(replay(g,data,0)[1],[])
        data['oi'].clear()
        self.assertRaises(ValueError,replay,g,data,0)
