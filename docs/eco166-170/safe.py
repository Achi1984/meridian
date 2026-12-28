"""ECO169. Synthetic SQLite journal only. No broker or runtime imports."""
import sys,json,hashlib,sqlite3
from pathlib import Path
from contextlib import closing
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/x) for x in ('end145','end155','end160','eco141-145','eco151-155','eco156-160')]
from budget import Request,Pool,need
from openrisk import assess
def encode(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(body):return hashlib.sha256(body.encode()).hexdigest()
def initialize(path,limits,accounts):
    need(accounts and len(set(accounts))==len(accounts),'accounts')
    with closing(Pool(':memory:',*limits)):pass
    with open(path,'xb'):pass
    body=encode(dict(limits=limits,accounts=sorted(accounts),events=[]))
    with closing(sqlite3.connect(path)) as db,db:
        db.execute('CREATE TABLE simulation(id INTEGER PRIMARY KEY CHECK(id=1), body TEXT NOT NULL)')
        db.execute('INSERT INTO simulation VALUES(1,?)',(body,))
    return digest(body)

def create_pair(path,witness,limits,accounts):
    pin=initialize(path,limits,accounts)
    with open(witness,'xb'):pass
    with closing(sqlite3.connect(witness)) as db,db:
        db.execute('CREATE TABLE checkpoint(id INTEGER PRIMARY KEY CHECK(id=1), count INTEGER, pin TEXT)')
        db.execute('INSERT INTO checkpoint VALUES(1,0,?)',(pin,))
    return pin

def transact(path,witness,expected,event,marks,max_age):
    """Callers must retain the most recent pin independently. No automatic retries."""
    uri=Path(path).resolve().as_uri()+'?mode=rw'
    with closing(sqlite3.connect(uri,uri=True)) as db,db:
        db.execute('ATTACH DATABASE ? AS witness',(Path(witness).resolve().as_uri()+'?mode=rw',))
        for name in ('main','witness'):
            need(db.execute(f'PRAGMA {name}.journal_mode').fetchone()[0]=='delete','journal mode')
            db.execute(f'PRAGMA {name}.synchronous=FULL')
        db.execute('BEGIN IMMEDIATE')
        (body,),=db.execute('SELECT body FROM simulation WHERE id=1')
        need(digest(body)==expected,'stale pin or modified journal')
        doc=json.loads(body)
        need(db.execute('SELECT count,pin FROM witness.checkpoint WHERE id=1').fetchone()==(len(doc['events']),expected),'checkpoint mismatch')
        with closing(Pool(':memory:',*doc['limits'])) as pool:
            terms={}
            fills={}
            def apply(ev):
                args=ev.copy()
                if 'request' in args:
                    r=Request(**args['request'])
                    need(r.account in doc['accounts'],'unknown account')
                    args['request']=r
                applied=pool.apply(**args)
                if applied and 'request' in args:terms[r.token]=r
                if applied and ev['action']=='entry_fill':fills[ev['token']]=ev['ts']
                return applied
            for old in doc['events']:need(apply(old),'duplicate in archive')
            before=pool.state()
            active={k:terms[k] for k,v in before['orders'].items() if v['open']}
            new=json.loads(encode(event))
            if not apply(new):return expected
            if new['action']=='reserve':
                after=pool.state()
                if after['day']!=before['day']:
                    before['remaining']+=before['used']
                for k in active:
                    need(k in marks and marks[k][0]>=fills[k],'marks before last fill')
                need(assess(before,active,marks,new['ts'],max_age,after['risk']-before['risk']),'open loss or marks')
            doc['events'].append(new)
            updated=encode(doc)
            db.execute('UPDATE simulation SET body=? WHERE id=1',(updated,))
            db.execute('UPDATE witness.checkpoint SET count=?,pin=? WHERE id=1',(len(doc['events']),digest(updated)))
            return digest(updated)
