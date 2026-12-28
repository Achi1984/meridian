"""Offline-only. Synthetic events are never submitted to any service."""
from pathlib import Path
import sys,sqlite3
from contextlib import closing,contextmanager
from dataclasses import dataclass
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'end95'))
from guard import D,need,tick,positive,receive,validate_fill,Bar,BAR,valid

@dataclass(frozen=True)
class Packet:
    bar:Bar
    observed:int
    seq:int

def stream(packets):
    """Only final bars in contiguous source and receipt order."""
    need(len(packets)==97,'incomplete')
    for i,p in enumerate(packets):
        tick(p.observed)
        need(type(p.seq)==int and p.seq>0 and p.observed>=p.bar.start+BAR,'premature')
        if i:need(p.seq==packets[i-1].seq+1 and p.observed>=packets[i-1].observed,'sequence')
    return receive([p.bar for p in packets],packets[-1].observed)

@contextmanager
def tx(db):
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=rw',uri=True,timeout=2)) as c:
        c.execute('PRAGMA synchronous=FULL')
        c.execute('BEGIN IMMEDIATE')
        need(c.execute('PRAGMA quick_check').fetchall()==[('ok',)],'damaged')
        yield c
        c.commit()

def fresh(db,cap):
    need(type(cap)==int and 0<cap<10**12,'cap')
    Path(db).touch(exist_ok=False)
    with tx(db) as c:
        c.execute('CREATE TABLE policy(cap INTEGER, revision INTEGER)')
        c.execute('INSERT INTO policy VALUES(?,0)',(cap,))
        c.execute('CREATE TABLE claims(id TEXT PRIMARY KEY, symbol TEXT UNIQUE, units INTEGER, state TEXT, decision INTEGER, arrival INTEGER, expiry INTEGER, qty INTEGER, cash TEXT)')
        c.execute('CREATE TABLE fills(ticket TEXT PRIMARY KEY, parent TEXT, qty INTEGER, price TEXT, ts INTEGER)')

def status(c,expected):
    (cap,revision),=c.execute('SELECT cap,revision FROM policy')
    need(type(expected)==int and expected==revision,'checkpoint')
    used,count=c.execute('SELECT coalesce(sum(units),0),count(*) FROM claims').fetchone()
    need(0<=used<=cap and count<=revision,'invalid budget')
    return cap-used

def claim(db,revision,key,symbol,units,decision,arrival,expiry,qty,hook=lambda _:None):
    """Standalone synthetic budget test. No account or network handle."""
    need(valid(symbol) and type(key)==str and bool(key),'identity')
    for x in (units,qty):need(type(x)==int and 0<x<10**12,'amount')
    for t in (decision,arrival,expiry):tick(t)
    need(decision<arrival<=expiry,'time')
    with tx(db) as c:
        need(status(c,revision)>=units,'budget')
        need(not c.execute("SELECT 1 FROM claims WHERE state='BREACH'").fetchone(),'halted')
        need(not c.execute('SELECT 1 FROM claims WHERE symbol=? OR id=?',(symbol,key)).fetchone(),'already held')
        c.execute("INSERT INTO claims VALUES(?,?,?,'HELD',?,?,?,?,NULL)",(key,symbol,units,decision,arrival,expiry,qty))
        c.execute('UPDATE policy SET revision=revision+1')
        hook('before_commit')
    hook('after_commit')

def stage(db,revision,e,decision,arrival,expiry,qty,cap_cents):
    tick(e.end);tick(e.available_by)
    need(e.matched is True and e.key=='ALGO-USDT-SWAP/240/'+str(e.end) and e.end<=e.available_by<decision,'signal')
    claim(db,revision,e.key,'ALGO',cap_cents,decision,arrival,expiry,qty)

def record(db,revision,key,ticket,qty,price,when,hook=lambda _:None):
    """Retain the entire reservation after partial execution, even on adverse prices."""
    tick(when);positive(price)
    need(valid(ticket) and type(qty)==int and qty>0,'receipt')
    with tx(db) as c:
        status(c,revision)
        state,arrival,expiry,target,cap=c.execute('SELECT state,arrival,expiry,qty,units FROM claims WHERE id=?',(key,)).fetchone() or (None,)*5
        need(state in ('HELD','PARTIAL'),'inactive')
        rows=c.execute('SELECT qty,price,ts FROM fills WHERE parent=?',(key,)).fetchall()
        need(max([arrival]+[x[2] for x in rows])<=when<=expiry,'timestamp')
        need(not c.execute('SELECT 1 FROM fills WHERE ticket=?',(ticket,)).fetchone(),'duplicate fill')
        total=sum(x[0] for x in rows)+qty
        need(total<=target,'overfill')
        value=sum(q*D(p) for q,p,_ in rows)+qty*price
        debit=value*10*D('1.0007')
        label='BREACH' if debit*100>cap else ('PENDING' if total==target else 'PARTIAL')
        c.execute('INSERT INTO fills VALUES(?,?,?,?,?)',(ticket,key,qty,str(price),when))
        c.execute('UPDATE claims SET state=?,cash=? WHERE id=?',(label,str(debit),key))
        c.execute('UPDATE policy SET revision=revision+1')
        hook('before_commit')
    hook('after_commit')
    return label

def confirm(db,revision,e,confirmed):
    with tx(db) as c:
        status(c,revision)
        state,decision,arrival,expiry,qty=c.execute('SELECT state,decision,arrival,expiry,qty FROM claims WHERE id=?',(e.key,)).fetchone() or (None,)*5
        need(state=='PENDING','no complete receipt')
        rows=c.execute('SELECT qty,price,ts FROM fills WHERE parent=?',(e.key,)).fetchall()
        price=sum(q*D(p) for q,p,t in rows)/qty
        validate_fill(e,key=e.key,received=e.available_by,decision=decision,arrival=arrival,
            executed=max(t for q,p,t in rows),confirmed=confirmed,requested=qty,
            filled=sum(q for q,p,t in rows),price=price,expiry=expiry)
        c.execute("UPDATE claims SET state='CONFIRMED' WHERE id=?",(e.key,))
        c.execute('UPDATE policy SET revision=revision+1')
    return price

def fixture():
    """Only year-2000 fabricated measurements for fault injection."""
    packets=[]
    for i in range(97):
        t=(1052000+i)*BAR
        bar=Bar(t,D(10),D(11),D(9),D(9 if i==96 else 10),D(20 if i==96 else 5),True)
        packets.append(Packet(bar,t+BAR+10,i+1))
    return packets
