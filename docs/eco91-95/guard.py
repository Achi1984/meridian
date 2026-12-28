"""Offline-only validation. No order adapter. Only synthetic budget reservations."""
from dataclasses import dataclass
from decimal import Decimal as D
from statistics import median
import sqlite3
from pathlib import Path
from contextlib import closing
BAR=900000
LIMIT=1798758000000
def need(test,reason):
    if not test:raise ValueError(reason)
def tick(t):need(type(t)==int and 0<t<LIMIT,'time')
def positive(x):need(type(x) in (D,int) and D(x).is_finite() and x>0,'amount')
@dataclass(frozen=True)
class Bar:
    start:int
    o:D
    h:D
    l:D
    c:D
    volume:D
    final:bool
@dataclass(frozen=True)
class Evidence:
    end:int
    available_by:int
    matched:bool
    key:str

def receive(bars,available_by):
    """Fixed ALGO-240 rule. Exactly 97 complete bars. No next open input."""
    tick(available_by)
    need(len(bars)==97,'window')
    for i,b in enumerate(bars):
        tick(b.start)
        need(b.final is True and b.start%BAR==0 and b.start==bars[0].start+i*BAR,'bar')
        for v in (b.o,b.h,b.l,b.c,b.volume):positive(v)
        need(b.l<=min(b.o,b.c)<=max(b.o,b.c)<=b.h,'OHLC')
    b=bars[-1]
    end=b.start+BAR
    need(end<=available_by,'unclosed')
    match=(b.h>=D('1.02')*bars[-4].o and b.c<b.o and b.c<=D('.995')*b.h and
           b.volume>=D('1.5')*median(x.volume for x in bars[:-1]))
    return Evidence(end,available_by,match,'ALGO-USDT-SWAP/240/'+str(end))

def validate_fill(e,*,key,received,decision,arrival,executed,confirmed,requested,filled,price,expiry):
    """Validate a supplied sequence. No imputed prices, deadlines or receipts."""
    times=(e.end,e.available_by,received,decision,arrival,executed,confirmed,expiry)
    for t in times:tick(t)
    need(e.matched is True and key==e.key=='ALGO-USDT-SWAP/240/'+str(e.end),'identity')
    need(e.end<=e.available_by<=received<decision<arrival<=executed<=confirmed<=expiry,'causality')
    need(type(requested)==type(filled)==int and requested==filled>0,'fill')
    positive(price)
    return price

def gold_check(balance,price,units,contract,step,minimum,other_cap):
    """Check proposed CFD lots using verified inputs only. No sizing or placement."""
    for x in (balance,price,units,contract,step,minimum,other_cap):positive(x)
    need(units>=minimum and units%step==0,'lot')
    notional=units*contract*price
    need(notional<=min(40000,D('.4')*balance,other_cap) and notional*D('.015')<=balance*D('.006'),'gold cap')
    return notional

def initialize(db,cap,groupcap,mapping):
    """Initialize a fresh synthetic test ledger explicitly. Never replace a ledger."""
    for x in (cap,groupcap):need(type(x)==int and 0<x<2**60,'risk')
    need(mapping and all(valid(s) for p in mapping.items() for s in p),'mapping')
    with Path(db).open('xb'):pass
    with closing(sqlite3.connect(db)) as c, c:
        c.execute('CREATE TABLE limits(total INTEGER, bucket INTEGER)')
        c.execute('INSERT INTO limits VALUES(?,?)',(cap,groupcap))
        c.execute('CREATE TABLE groups95(symbol TEXT PRIMARY KEY, g TEXT)')
        c.executemany('INSERT INTO groups95 VALUES(?,?)',mapping.items())
        c.execute('CREATE TABLE holds(k TEXT PRIMARY KEY, symbol TEXT UNIQUE, g TEXT, amount INTEGER)')

def valid(s):
    return type(s)==str and bool(s) and s.isascii() and s.isalnum() and s==s.upper()

def reserve(db,key,instrument,risk):
    """Single fixed budget. Missing ledger, unknown symbols and retries stay blocked."""
    need(type(risk)==int and 0<risk<2**60,'risk')
    need(valid(key) and valid(instrument),'id')
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=rw',uri=True)) as c, c:
        c.execute('BEGIN IMMEDIATE')
        (cap,groupcap),=c.execute('SELECT * FROM limits')
        row=c.execute('SELECT g FROM groups95 WHERE symbol=?',(instrument,)).fetchone()
        need(row is not None,'unknown instrument')
        group=row[0]
        need(not c.execute('SELECT 1 FROM holds WHERE k=? OR symbol=?',(key,instrument)).fetchone(),'duplicate')
        total,bucket=c.execute('SELECT coalesce(sum(amount),0),coalesce(sum(case when g=? then amount end),0) FROM holds',(group,)).fetchone()
        need(total+risk<=cap and bucket+risk<=groupcap,'budget')
        c.execute('INSERT INTO holds VALUES (?,?,?,?)',(key,instrument,group,risk))
