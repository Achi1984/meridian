"""Offline rehearsal only. No real inputs, credentials, timers, or trading interfaces."""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import sqlite3

PIN = "839b9264ba5d11698433c5faf2b667fe0f015256952c5dddc0fb204315aa4dde"
DAY = 86400000
START = 946684800000  # 2000-01-01 UTC, synthetic clock only
END = START + DAY
# Test intervals and delay bounds are fixtures, not production parameters.
GRID = {"TEST_A": 900000, "TEST_B": 3600000, "TEST_C": 300000}
LIMIT = 5000
EXPECTED = frozenset((s,t) for s,step in GRID.items() for t in range(START+step,END+1,step))
FIELDS = {"source","close","published","received","stored","version","payload"}


def require_locked():
    root = Path(__file__).resolve().parent.parent
    path = root/"freeze-183"/"freeze.json"
    if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=PIN:
        raise PermissionError("LOCKED")


def deny(*args, **kwargs):
    raise PermissionError("LOCKED")


def fixture():
    return [dict(source=s, close=t, published=t+500, received=t+900, stored=t+950,
                 version=1, payload="SYNTHETIC")
            for s,t in sorted(EXPECTED,key=lambda key:(key[1],key[0]))]


def encode(p):
    return json.dumps(p,sort_keys=True,separators=(',',':')).encode('ascii')


def validate(p):
    if (type(p) is not dict or set(p)!=FIELDS or
        any(type(p[k]) is not int for k in ('close','published','received','stored','version')) or
        type(p['source']) is not str or (p['source'],p['close']) not in EXPECTED or
        type(p['payload']) is not str or p['payload']!='SYNTHETIC' or
        not 1<=p['version']<=999 or
        not p['close']<=p['published']<=p['received']<=p['stored']<END+DAY):
        raise ValueError('invalid synthetic record')


def check_revision(old,p):
    if old is None:
        if p['version']!=1:
            raise ValueError('missing first edition')
    elif (old['version']+1!=p['version'] or
          any(p[k]<=old[k] for k in ('published','received','stored'))):
        raise ValueError('invalid revision history')


def _as_of(history,cut):
    """Synthetic test oracle. Version number only, no retroactive substitutions."""
    if type(cut) is not int or not START<=cut<END+DAY:
        raise ValueError('invalid test clock')
    previous=None
    eligible=None
    for p in history:
        validate(p)
        if previous and (p['source'],p['close'])!=(previous['source'],previous['close']):
            raise ValueError('mixed intervals')
        check_revision(previous,p)
        if p['stored']<=cut:
            eligible=p['version']
        previous=p
    return eligible


class _Day:
    ingest = read = export = activate = evaluate = staticmethod(deny)

    def __init__(self,db):
        self._db=db
        self._sealed=None
        self._invalid=False
        self._latest={}
        self._last=START
        db.execute("CREATE TABLE journal(seq INTEGER PRIMARY KEY, packet BLOB, digest BLOB)")

    def append(self,packet):
        if self._sealed is not None or self._invalid:
            deny()
        try:
            validate(packet)
            packet=packet.copy()
            key=packet['source'],packet['close']
            check_revision(self._latest.get(key),packet)
            if packet['stored']<self._last:
                raise ValueError('non-monotone receipt journal')
            data=encode(packet)
            with self._db:
                last=self._db.execute("SELECT digest FROM journal ORDER BY seq DESC LIMIT 1").fetchone()
                digest=hashlib.sha256((last[0] if last else bytes(32))+data).digest()
                self._db.execute("INSERT INTO journal(packet,digest) VALUES (?,?)",(data,digest))
            self._latest[key]=packet
            self._last=packet['stored']
        except Exception:
            self._invalid=True
            raise

    def _audit(self):
        previous=bytes(32)
        versions={}
        last=START
        timely=True
        for expected,(seq,raw,digest) in enumerate(self._db.execute(
                "SELECT seq,packet,digest FROM journal ORDER BY seq"),1):
            p=json.loads(raw)
            validate(p)
            key=p['source'],p['close']
            check_revision(versions.get(key),p)
            if (seq!=expected or raw!=encode(p) or
                p['stored']<last or hashlib.sha256(previous+raw).digest()!=digest):
                raise ValueError('broken journal')
            if p['version']==1 and p['stored']>p['close']+LIMIT:
                timely=False
            previous=digest
            last=p['stored']
            versions[key]=p
        if versions!=self._latest or self._invalid or (self._sealed is not None and previous!=self._sealed):
            raise ValueError('untrusted')
        return previous,versions.keys()==EXPECTED,timely

    def seal(self):
        if self._sealed is not None:
            deny()
        digest,full,timely=self._audit()
        if not (full and timely):
            raise ValueError('incomplete or late')
        self._sealed=digest
        self._db.execute('PRAGMA query_only=ON')

    def health(self):
        try:
            _,full,timely=self._audit()
            return dict(state='LOCKED',integrity='OK',coverage='OK' if full else 'GAP',
                        timeliness=('OK' if full else 'UNKNOWN') if timely else 'LATE')
        except Exception:
            self._invalid=True
            return dict(state='LOCKED',integrity='FAIL',coverage='UNKNOWN',timeliness='UNKNOWN')


@contextmanager
def simulation():
    require_locked()
    db=sqlite3.connect(':memory:')
    try:
        yield _Day(db)
    finally:
        db.close()


if __name__=='__main__':
    with simulation() as day:
        for record in fixture():
            day.append(record)
        day.seal()
        print(json.dumps(day.health(),sort_keys=True))
