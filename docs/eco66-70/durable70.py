"""Offline-only synthetic ledger. No order dispatch, network, or bot imports."""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
from contextlib import closing
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'end65'))
from guard65 import Ledger, CAP, integer, require
from reconcile69 import verify

def encode(x):
    return json.dumps(x,separators=(',',':'),allow_nan=False)

def digest(previous,text):
    return hashlib.sha256((previous+'|'+text).encode()).hexdigest()

def connect(path):
    db=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=rw',uri=True,
                       timeout=20,isolation_level=None)
    db.execute('PRAGMA synchronous=FULL')
    return db

def create(path,budget):
    integer(budget,1,CAP)
    # Exclusive initialisation. A failed initialisation must be inspected.
    os.close(os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600))
    with closing(connect(path)) as db:
        db.execute('PRAGMA journal_mode=DELETE')
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE meta(id INTEGER PRIMARY KEY CHECK(id=1),budget INTEGER,n INTEGER,head TEXT,block TEXT)')
        db.execute('CREATE TABLE events(seq INTEGER PRIMARY KEY,body TEXT NOT NULL,hash TEXT NOT NULL)')
        db.execute('INSERT INTO meta VALUES(1,?,0,?,NULL)',(budget,digest('v1',str(budget))))
        db.commit()

class State:
    def __init__(self,budget):
        self.ledger=Ledger(budget)
        self.seen={}
        self.fills={}
        self.exec_ids=set()
        self.term={}
        self.books={}

    def apply(self,event):
        require(type(event) is list and len(event)>=3,'bad event')
        kind,key,*args=event
        integer(key)
        require(type(kind) is str and kind in ('reserve','fill','terminal','journal'),'bad kind')
        ident=(kind,key)
        if kind=='fill':
            require(len(args)==5,'fill shape')
            seq,eid,px,qty,bp=args
            integer(seq)
            integer(eid)
            ident+=(seq,)
        text=encode(event)
        if ident in self.seen:
            require(self.seen[ident]==text,'conflicting retry')
            return False
        if kind=='reserve':
            require(len(args)==3,'reserve shape')
            self.ledger.reserve(key,*args)
            self.fills[key]=[]
        else:
            require(key in self.fills,'unknown order')
            rec=self.ledger.records[key]
            require(not rec.final,'already closed')
            if kind=='fill':
                require(eid not in self.exec_ids,'execution id reused')
                require(key not in self.term and key not in self.books,'receipt after final evidence')
                self.ledger.fill(key,seq,px,qty,bp)
                self.fills[key].append(args)
                self.exec_ids.add(eid)
            elif kind=='terminal':
                require(len(args)==1 and type(args[0]) is list and len(args[0])==4,'terminal shape')
                for i in args[0]:integer(i,0)
                require(args[0]==[len(rec.fills),rec.filled,rec.value,rec.fees],'terminal mismatch')
                self.term[key]=args[0]
            else:
                require(len(args)==1 and type(args[0]) is list,'journal shape')
                require(encode(args[0])==encode(self.fills[key]),'independent journal mismatch')
                self.books[key]=args[0]
            if key in self.term and key in self.books:
                p=rec.order
                totals=verify(p.limit,p.max_bp,p.lots,self.fills[key],self.term[key],self.books[key])
                self.ledger.finish(key,*totals,terminal=True)
        require(self.ledger.available>=0,'budget exceeded')
        self.seen[ident]=text
        return True

def restore(db):
    require(db.execute('PRAGMA quick_check').fetchall()==[('ok',)],'database damaged')
    (budget,n,head,block),=db.execute('SELECT budget,n,head,block FROM meta').fetchall()
    integer(budget,1,CAP)
    state=State(budget)
    prior=digest('v1',str(budget))
    count=0
    for i,body,h in db.execute('SELECT seq,body,hash FROM events ORDER BY seq'):
        count+=1
        require(i==count and digest(prior,body)==h,'broken journal')
        require(state.apply(json.loads(body)),'duplicated journal record')
        prior=h
    require(count==n and prior==head,'incomplete journal')
    return state,n,head,block

def submit(path,event,hook=None):
    with closing(connect(path)) as db:
        db.execute('BEGIN IMMEDIATE')
        state,n,head,block=restore(db)
        require(block is None,'durable stop')
        try:
            require(type(event) is list,'event list required')
            text=encode(event)
            new=state.apply(json.loads(text))
        except (ValueError,TypeError,OverflowError,RecursionError) as err:
            db.execute('UPDATE meta SET block=? WHERE id=1',(str(err)[:160] or 'invalid event',))
            db.commit()
            raise ValueError('stopped for reconciliation') from err
        if not new:
            db.rollback()
            return 'DUPLICATE'
        h=digest(head,text)
        db.execute('INSERT INTO events VALUES(?,?,?)',(n+1,text,h))
        db.execute('UPDATE meta SET n=?,head=? WHERE id=1',(n+1,h))
        if hook:hook('before_commit')
        db.commit()
        if hook:hook('after_commit')
        return 'NEW'

def snapshot(path):
    with closing(connect(path)) as db:
        db.execute('BEGIN')
        state,n,_,block=restore(db)
        records=state.ledger.records
        return dict(count=n,available=state.ledger.available,blocked=block is not None,
                    held=sum(x.held for x in records.values()),
                    spent=sum(x.value+x.fees for x in records.values()),
                    orders={k:r.status for k,r in records.items()})

def signal_key(account, bot, bar):
    """One buy intent per synthetic account, bot and bar. Never use a retry number."""
    integer(account,1,999)
    integer(bot,1,999)
    integer(bar,1,999999)
    return (account*1000+bot)*1000000+bar
