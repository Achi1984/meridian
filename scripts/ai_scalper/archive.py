import fcntl,json,os,shutil,sqlite3,time,zlib
from pathlib import Path
os.umask(0o077)
os.nice(15)
os.chdir(Path(__file__).parent)
lock=open('archive.lock','a')
fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
p=Path('/data/scalper-v1')
s=sqlite3.connect('file:/data/scalper-v1/ledger.sqlite?mode=ro',uri=True)
s.execute('pragma query_only=on')
d=sqlite3.connect('history.sqlite')
d.execute('pragma synchronous=FULL')
d.execute('create table if not exists tape(t integer primary key,raw blob not null)')
d.execute('create table if not exists refs(name text primary key,doc text)')
for name in ['status.json','comparison-v1.json','maker-volume-v3/status.json']:
    with d:
        d.execute('insert or ignore into refs values(?,?)',(name,(p/name).read_text()))
t=d.execute('select max(t) from tape').fetchone()[0] or 1797758733
while True:
    try:
        if shutil.disk_usage('.').free<2147483648 or Path('history.sqlite').stat().st_size>1073741824:
            raise RuntimeError('storage limit')
        rows=s.execute('select ts,batch from ticks where ts>? order by ts limit 120',(t,)).fetchall()
        if rows:
            last=t
            for u,_ in rows:
                if u!=last+1 and (last==1797758733 or not s.execute('select 1 from gaps where ts=? and missed=?',(u,u-last-1)).fetchone()):
                    raise RuntimeError('unexplained gap')
                last=u
            with d:
                d.execute('insert into tape values(?,?)',(last,zlib.compress(json.dumps(rows).encode(),1)))
            t=last
        time.sleep(.12 if len(rows)==120 else 15)
    except sqlite3.OperationalError as e:
        print(e,flush=True)
        time.sleep(10)
