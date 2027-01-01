"""Opt-in local capture. Dedicated SQLite file and a single writer only."""
import asyncio,json,sqlite3,sys
from pathlib import Path
sys.path.insert(0,str(Path('../btc201-210').resolve()))
from liquidations import now,URL,init,save

def database(path,cap):
    if cap<65536:
        raise ValueError('cap too small')
    db=sqlite3.connect(path)
    try:
        pages=cap//db.execute('pragma page_size').fetchone()[0]
        if db.execute(f'pragma max_page_count={pages}').fetchone()[0]>pages:
            raise ValueError('existing database exceeds cap')
        init(db)
        with db:
            db.execute("UPDATE sessions SET status='interrupted' WHERE end_ms IS NULL")
        return db
    except BaseException:
        db.close()
        raise

async def monitor(path,seconds,cap,connect):
    if not 1<=seconds<=86400:
        raise ValueError('duration')
    db=database(path,cap)
    clock=asyncio.get_running_loop().time
    end=clock()+seconds
    delay=1
    try:
        while end>clock():
            with db:
                key=db.execute("INSERT INTO sessions(start_ms,status) VALUES(?,'starting')",(now(),)).lastrowid
            status='interrupted'
            try:
                async with asyncio.timeout_at(end):
                    async with connect(URL,open_timeout=12,close_timeout=3) as ws:
                        with db:
                            db.execute("UPDATE sessions SET connected_ms=?,status='open' WHERE rowid=?",(now(),key))
                        while True:
                            msg=await ws.recv()
                            stamp=now()
                            save(db,json.loads(msg),stamp)
                            delay=1
            except (OSError,ConnectionError,TimeoutError) as exc:
                status='finished' if clock()>=end else type(exc).__name__
            except Exception as exc:
                status=type(exc).__name__
                if not status.startswith('ConnectionClosed'):
                    raise
            finally:
                with db:
                    db.execute('UPDATE sessions SET end_ms=?,status=? WHERE rowid=?',(now(),status,key))
            await asyncio.sleep(max(0,min(delay,end-clock())))
            delay=min(60,delay*2)
    finally:
        db.close()

if __name__=='__main__':
    from websockets.asyncio.client import connect
    asyncio.run(monitor(sys.argv[1],int(sys.argv[2]),64*1024**2,connect))
