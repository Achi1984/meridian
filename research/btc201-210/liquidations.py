"""Bounded local recorder, no orders or credentials."""
import asyncio,json,sqlite3,time,sys,math

URL='wss://fstream.binance.com/market/ws/!forceOrder@arr'
SYMBOLS={'BTCUSDT','ALGOUSDT','DOTUSDT','XRPUSDT'}

def init(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS reports(
        symbol TEXT, side TEXT, trade_ms INTEGER, event_ms INTEGER,
        received_ms INTEGER, cumulative TEXT, average TEXT, raw TEXT UNIQUE);
    CREATE TABLE IF NOT EXISTS sessions(
        start_ms INTEGER, connected_ms INTEGER, end_ms INTEGER, status TEXT);
    """)

def save(db,event,received):
    if event.get('e')!='forceOrder':
        return 0
    o=event['o']
    if o['s'] not in SYMBOLS:
        return 0
    if (o['S'] not in ('BUY','SELL') or min(int(o['T']),int(event['E']))<=0 or
        any(not math.isfinite(float(o[k])) or float(o[k])<0 for k in ('z','ap'))):
        raise ValueError('bad report')
    with db:
        return db.execute('INSERT OR IGNORE INTO reports VALUES(?,?,?,?,?,?,?,?)',
            (o['s'],o['S'],int(o['T']),int(event['E']),received,str(o['z']),str(o['ap']),
             json.dumps(event,sort_keys=True,separators=(',',':')))).rowcount

def now():
    return time.time_ns()//1000000

async def record(path,seconds):
    from websockets.asyncio.client import connect
    if not 1<=seconds<=3600:
        raise ValueError('duration 1..3600 seconds')
    db=sqlite3.connect(path)
    init(db)
    with db:
        key=db.execute("INSERT INTO sessions(start_ms,status) VALUES(?,'starting')",(now(),)).lastrowid
    status='interrupted'
    try:
        async with connect(URL,open_timeout=12,close_timeout=3) as ws:
            with db:
                db.execute("UPDATE sessions SET connected_ms=?,status='open' WHERE rowid=?",(now(),key))
            end=time.monotonic()+seconds
            while time.monotonic()<end:
                try:
                    msg=await asyncio.wait_for(ws.recv(),end-time.monotonic())
                except asyncio.TimeoutError:
                    break
                stamp=now()
                save(db,json.loads(msg),stamp)
            status='finished'
    except Exception as exc:
        status=type(exc).__name__
        raise
    finally:
        with db:
            db.execute('UPDATE sessions SET end_ms=?,status=? WHERE rowid=?',(now(),status,key))
        db.close()

if __name__=='__main__':
    asyncio.run(record(sys.argv[1],int(sys.argv[2])))
