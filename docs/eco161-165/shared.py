"""ECO163. Synthetic SQLite journal only. No broker or runtime imports."""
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

def transact(path,expected,event,marks,max_age):
    """Callers must retain the most recent pin independently. No automatic retries."""
    uri=Path(path).resolve().as_uri()+'?mode=rw'
    with closing(sqlite3.connect(uri,uri=True)) as db,db:
        db.execute('BEGIN IMMEDIATE')
        (body,),=db.execute('SELECT body FROM simulation WHERE id=1')
        need(digest(body)==expected,'stale pin or modified journal')
        doc=json.loads(body)
        with closing(Pool(':memory:',*doc['limits'])) as pool:
            terms={}
            def apply(ev):
                args=ev.copy()
                if 'request' in args:
                    r=Request(**args['request'])
                    need(r.account in doc['accounts'],'unknown account')
                    args['request']=r
                applied=pool.apply(**args)
                if applied and 'request' in args:terms[r.token]=r
                return applied
            for old in doc['events']:need(apply(old),'duplicate in archive')
            before=pool.state()
            active={k:terms[k] for k,v in before['orders'].items() if v['open']}
            new=json.loads(encode(event))
            if not apply(new):return expected
            if new['action']=='reserve':
                after=pool.state()
                need(assess(before,active,marks,new['ts'],max_age,after['risk']-before['risk']),'open loss or marks')
            doc['events'].append(new)
            updated=encode(doc)
            db.execute('UPDATE simulation SET body=? WHERE id=1',(updated,))
            return digest(updated)
