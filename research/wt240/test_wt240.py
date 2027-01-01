from unittest import TestCase
from tempfile import TemporaryDirectory
import json
from validate import START,BAR,Path,clock,cascade,signals,replay,from_recorder,summary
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

    def test_expired_and_delayed(self):
        with archive(self.db) as db,db:
            expired=packet(START).replace('FILLED','EXPIRED')
            self.assertEqual(ingest(db,'a',START,expired.replace('"z": "2"','"z": "0"')),'unfilled')
            self.assertEqual(ingest(db,'a',START,expired),'same')
            self.assertEqual(ingest(db,'a',START+1,expired),'duplicate')
            self.assertEqual(status(db)['events'],1)

    def test_heartbeat(self):
        with archive(self.db) as db,db:
            for t in range(START,START+2*BAR+1,1000):
                raw=json.dumps(dict(stream='solusdt@markPrice@1s',data=dict(e='markPriceUpdate',E=t,s='SOLUSDT')))
                ingest(db,'a',t,raw)
            self.assertEqual(status(db)['complete_bars'],[START,START+BAR])
            db.execute('delete from heartbeat where ms=?',(START+BAR,))
            self.assertEqual(status(db)['complete_bars'],[START,START+BAR])
            db.execute('delete from heartbeat where ms between ? and ?',(START+BAR-1000,START+BAR+1000))
            self.assertFalse(status(db)['complete_bars'])

    def test_archived_evidence(self):
        import csv
        with open('hours.csv') as f:rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),192)
        for group,chunk in [('overlap',rows[:24]),('new',rows[24:])]:
            result=json.loads(Path('results.json').read_text())[group]
            self.assertEqual(sum(int(x['events']) for x in chunk),result['messages'])
            self.assertEqual(sum(int(x['bursts']) for x in chunk),result['observed_bursts'])
            self.assertEqual(sum(int(x['same_bar']) for x in chunk),result['same_bar'])
            self.assertTrue(all(len(x['parquet_sha256'])==64 for x in chunk))
            self.assertFalse(result['missing'])
            self.assertEqual(summary(group,result['path']),result['summary'])

    def test_recorder_to_replay(self):
        from recorded import recorded
        origin=START-100*BAR
        bars=[[100,100,100,100,10,9] for i in range(120)]
        bars[101][5]=6
        bars[102][1]=103
        btc=[b[:] for b in bars]
        btc[101][3]=101
        context=dict(origin_ms=origin,bar_ms=BAR,closed_until_ms=origin+120*BAR,
          symbol='SOLUSDT',reference='BTCUSDT',bars=bars,btc=btc,
          oi={100:3,101:2},rates={0:.0001},gaps=[],occupied_through_ms=0)
        with archive(self.db) as db,db:
            db.executemany('insert into heartbeat values(?,?,?)',[('a',t,t) for t in range(START,START+BAR+1,1000)])
            for delta in [0,1000,59000]:
                ingest(db,'a',START+delta,packet(START+delta,'BUY'))
            self.assertEqual(recorded(db,context,START,START+BAR)['path'][0]['status'],'tp')
            context['occupied_through_ms']=START+2*BAR
            self.assertEqual(recorded(db,context,START,START+BAR)['path'],[])
            self.assertRaises(ValueError,recorded,db,context,START,START+2*BAR)
