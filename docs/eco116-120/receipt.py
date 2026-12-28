"""Private temporary SQLite journal for synthetic evidence only."""
import sqlite3,hashlib,json
from slices import need
STAGES=('bar_final','received','signal','decision','arrival','fill')
class Journal:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS rehearsal120 (k TEXT, seq INTEGER, body TEXT, PRIMARY KEY(k,seq))')
    def close(self):self.db.close()
    def state(self,key):
        sym,bar=key.split('/')
        need(sym in ('ALGO240','WLD') and bar.isdecimal() and str(int(bar))==bar,'key')
        t=int(bar)
        need(0<t<1798758000000 and t%(900000 if sym=='ALGO240' else 1800000)==0,'bar')
        rows=self.db.execute('SELECT seq,body FROM rehearsal120 WHERE k=? ORDER BY seq',(key,)).fetchall()
        uncertain=False
        floor=ceiling=t
        for seq,(i,body) in enumerate(rows):
            stage,ts,err,source=json.loads(body)
            need(i==seq and i<6 and STAGES[i]==stage,'sequence')
            need(type(ts)==type(err)==int and err>=0 and type(source)==str and source.strip(),'fields')
            lo,hi=ts-err,ts+err
            need(0<lo and floor<=hi<1798758000000,'time')
            if not i:need(ts==t,'close')
            uncertain |= lo<ceiling
            floor,ceiling=max(lo,floor),hi
        return dict(n=len(rows),uncertain=uncertain,complete=len(rows)==6,
                    pin=hashlib.sha256(json.dumps([key,rows]).encode()).hexdigest())
    def ingest(self,key,seq,stage,ts,err,source):
        need(type(seq)==int and 0<=seq<6,'index')
        body=json.dumps([stage,ts,err,source],allow_nan=False)
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            old=self.db.execute('SELECT body FROM rehearsal120 WHERE k=? AND seq=?',(key,seq)).fetchone()
            if old:need(old[0]==body,'conflict')
            else:self.db.execute('INSERT INTO rehearsal120 VALUES(?,?,?)',(key,seq,body))
            self.state(key)
            return not old
