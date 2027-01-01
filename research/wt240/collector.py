"""Read-only SOL recorder. Python 3.11+, websockets 16.0, single POSIX writer."""
import asyncio,fcntl,json,math,sqlite3,sys,time,uuid
from contextlib import contextmanager
BAR=900000
URL='wss://fstream.binance.com/market/stream?streams=solusdt@forceOrder/solusdt@markPrice@1s'
def clock(event,received):
    if event//BAR==received//BAR:
        return event//BAR*BAR,event//1000

def complete(start,end,spans):
    if end<=start: raise ValueError('empty window')
    cursor=start
    for a,b in sorted(spans):
        if a>cursor:break
        cursor=max(b,cursor)
    return cursor>=end

@contextmanager
def archive(path):
    with open(str(path)+'.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        db=sqlite3.connect(path)
        try:
            db.executescript("""
            pragma journal_mode=WAL;
            pragma synchronous=FULL;
            create table if not exists log(session text,ms integer,kind text,detail text);
            create table if not exists heartbeat(session text,ms integer,exchange_ms integer);
            create table if not exists events(t integer,rx integer,d integer,price text,qty text,
              session text,raw text,primary key(t,d,price,qty));
            """)
            yield db
        finally:db.close()

def ingest(db,session,rx,raw):
    packet=json.loads(raw)
    msg=packet['data']
    if not isinstance(msg['E'],int) or abs(msg['E']-rx)>5000:raise ValueError('clock')
    if packet['stream']=='solusdt@markPrice@1s':
        if msg['e']!='markPriceUpdate' or msg['s']!='SOLUSDT':raise ValueError('market')
        db.execute('insert into heartbeat values(?,?,?)',(session,rx,msg['E']))
        return 'beat'
    if packet['stream']!='solusdt@forceOrder' or msg['e']!='forceOrder':raise ValueError('stream')
    o=msg['o']
    if o['s']!='SOLUSDT' or not isinstance(o['T'],int) or abs(o['T']-rx)>3600000:
        raise ValueError('order')
    d={'BUY':1,'SELL':-1}[o['S']]
    if o['X']=='EXPIRED' and float(o['z'])==0:
        db.execute('insert into log values(?,?,?,?)',(session,rx,'unfilled',raw))
        return 'unfilled'
    if o['X'] not in ('FILLED','EXPIRED') or not all(0<float(o[k])<math.inf for k in ('ap','z')):
        raise ValueError('fill')
    cursor=db.execute('insert or ignore into events values(?,?,?,?,?,?,?)',
                      (o['T'],rx,d,o['ap'],o['z'],session,raw))
    kind='duplicate' if not cursor.rowcount else 'same' if clock(o['T'],rx) else 'cross'
    if kind!='same':db.execute('insert into log values(?,?,?,?)',(session,rx,kind,raw))
    return kind

def spans(db):
    last=None
    for s,t,e in db.execute('select * from heartbeat order by rowid'):
        if last and s==last[0] and 0<t-last[1]<=3000 and 0<e-last[2]<=3000:
            yield last[1],t
        last=s,t,e

def merged(intervals):
    start=stop=None
    for a,b in intervals:
        if stop is not None and a==stop:
            stop=b
        else:
            if stop is not None:yield start,stop
            start,stop=a,b
    if stop is not None:yield start,stop

def status(db):
    parts=list(merged(spans(db)))
    bars=[b for a,z in parts for b in range((a+BAR-1)//BAR*BAR,z-BAR+1,BAR)]
    return dict(beats=db.execute('select count(*) from heartbeat').fetchone()[0],
                events=db.execute('select count(*) from events').fetchone()[0],
                connections=db.execute("select count(*) from log where kind='open'").fetchone()[0],
                errors=list(db.execute("select detail,count(*) from log where kind='error' group by detail")),
                intervals=parts,complete_bars=bars)

def now():return time.time_ns()//1000000

async def record(db):
    from websockets.asyncio.client import connect
    delay=1
    while True:
        sid=uuid.uuid4().hex
        try:
            async with connect(URL,open_timeout=12,close_timeout=2,max_size=65536,ping_interval=20) as ws:
                with db:db.execute('insert into log values(?,?,?,?)',(sid,now(),'open',URL))
                previous=0
                while True:
                    raw=await asyncio.wait_for(ws.recv(),6)
                    rx=now()
                    if rx<previous:raise ValueError('time reversal')
                    previous=rx
                    try:
                        with db:kind=ingest(db,sid,rx,raw)
                    except (ValueError,TypeError,KeyError,AttributeError,IndexError):
                        with db:db.execute('insert into log values(?,?,?,?)',(sid,rx,'invalid',raw))
                        raise
                    if kind=='beat':delay=1
        except sqlite3.Error:raise
        except Exception as exc:
            with db:db.execute('insert into log values(?,?,?,?)',(sid,now(),'error',str(exc)[:180]))
        finally:
            with db:db.execute('insert into log values(?,?,?,?)',(sid,now(),'end',''))
        await asyncio.sleep(delay)
        delay=min(delay*2,60)

if __name__=='__main__':
    with archive(sys.argv[1]) as db:
        try:asyncio.run(asyncio.wait_for(record(db),float(sys.argv[2]) if len(sys.argv)>2 else None))
        except (TimeoutError,KeyboardInterrupt):pass
        print(json.dumps(status(db)))
