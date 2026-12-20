"""One-shot recovery for the isolated 20261220 paper comparison."""
import fcntl, json, os, sqlite3, subprocess, sys, time
from pathlib import Path
import compare as c

def check(ok, reason):
    if not ok:
        raise ValueError(reason)

def take(f):
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except BlockingIOError:
        return False

def read(name):
    return json.loads(Path(name+'.json').read_text())

def main():
    os.chdir(Path(__file__).resolve().parent)
    os.umask(0o077)
    with open('resume.lock','a') as guard, open('lock','a') as lock:
        check(take(guard),'launcher busy')
        if not take(lock):
            s = read('status')
            check(s['start']==1797800167 and set(s['accounts'])==set(c.levels),'wrong run')
            check(0<=time.time()-s['asof']<180,'busy but stale')
            print('running',s['asof'])
            return
        check(read('start')==dict(after=1797800166,initial=1000,levels=c.levels,mode='paper'),'wrong run')
        raw = read('checkpoint')
        race = c.Race()
        c.restore(race,raw)
        t = race.base.asof
        check(race.base.start==1797800167 and type(t)==int and t>=race.base.start,'bad time')
        check(all(a.last==t for a in race.arms().values()),'mixed cursors')
        check(set(race.stats)==set(c.levels) and json.loads(c.encode(race))==raw,'bad state')
        if Path('status.json').exists():
            check(read('status')['asof']<=t,'rollback')
        with sqlite3.connect('file:/data/scalper-v1/ledger.sqlite?mode=ro',uri=True) as db:
            lo,hi = db.execute('select (select min(ts) from ticks),(select max(ts) from ticks)').fetchone()
            check(lo is not None and lo<=t+1 and t<=hi,'ledger gap or rollback')
        db.close()
        lock.close()
        with open('worker.log','ab') as log:
            p = subprocess.Popen([sys.executable,'-B','compare.py'],stdin=subprocess.DEVNULL,
                stdout=log,stderr=subprocess.STDOUT,start_new_session=True,close_fds=True)
        with open('lock','a') as probe:
            for i in range(50):
                time.sleep(.1)
                check(p.poll() is None,'worker exited')
                if not take(probe):
                    Path('resume.pid').write_text(str(p.pid))
                    print('resumed',t,p.pid)
                    return
                fcntl.flock(probe,fcntl.LOCK_UN)
        raise RuntimeError('startup unverified')

if __name__=='__main__':
    main()
