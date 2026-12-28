"""Offline reservations. Integer units in one reporting currency, no trading interface."""
from dataclasses import dataclass,asdict
import sqlite3,json

def require(test,reason):
    if not test: raise ValueError(reason)
def positive(x):return type(x) is int and 0<x<2**60
@dataclass(frozen=True)
class Caps:
    gross:int
    instrument:int
    group:int
    loss:int
    mapping:dict
@dataclass(frozen=True)
class Ticket:
    token:str
    account:str
    coin:str
    event:int
    direction:int
    nominal:int
    loss:int
    fees:int

class Budget:
    def __init__(self,path,caps):
        require(all(positive(v) for v in (caps.gross,caps.instrument,caps.group,caps.loss)),'limits')
        require(caps.mapping and all(isinstance(k,str) and k.isalpha() and k.isupper() and isinstance(v,str) and v.strip() for k,v in caps.mapping.items()),'mapping')
        self.spec=json.dumps(asdict(caps),sort_keys=True)
        self.db=sqlite3.connect(path)
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            self.db.execute('CREATE TABLE IF NOT EXISTS policy135(id INTEGER PRIMARY KEY,limits TEXT)')
            self.db.execute('CREATE TABLE IF NOT EXISTS tickets135(token TEXT PRIMARY KEY,body TEXT,phase TEXT)')
            self.db.execute('INSERT OR IGNORE INTO policy135 VALUES(1,?)',(self.spec,))
            self.check()
    def check(self):
        require(self.db.execute('SELECT limits FROM policy135 WHERE id=1').fetchone()==(self.spec,),'changed limits')
    def reserve(self,t):
        cfg=Caps(**json.loads(self.spec))
        require(all(type(x) is str and x.strip() for x in (t.token,t.account,t.coin)) and t.coin in cfg.mapping,'identity')
        require(positive(t.event) and t.event<1798758000000 and type(t.direction)==int and t.direction in (-1,1),'event')
        require(all(positive(x) for x in (t.nominal,t.loss,t.fees)),'unknown amount')
        body=json.dumps(asdict(t),sort_keys=True)
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            self.check()
            active=[]
            for key,raw,phase in self.db.execute('SELECT * FROM tickets135'):
                require(phase in ('pending','open','closed'),'phase')
                if key==t.token:
                    require(raw==body,'conflict')
                    return 'duplicate'
                x=Ticket(**json.loads(raw))
                require((x.coin,x.event,x.direction)!=(t.coin,t.event,t.direction),'shared signal')
                if phase!='closed':active.append(x)
            active.append(t)
            require(sum(x.loss+x.fees for x in active)<=cfg.loss,'loss')
            require(sum(x.nominal+x.fees for x in active)<=cfg.gross,'gross')
            require(sum(x.nominal for x in active if x.coin==t.coin)<=cfg.instrument,'instrument')
            require(sum(x.nominal for x in active if cfg.mapping[x.coin]==cfg.mapping[t.coin])<=cfg.group,'group')
            self.db.execute("INSERT INTO tickets135 VALUES(?,?,'pending')",(t.token,body))
            return 'reserved'
    def advance(self,token,phase):
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            self.check()
            row=self.db.execute('SELECT phase FROM tickets135 WHERE token=?',(token,)).fetchone()
            require(row and (row[0],phase) in [('pending','open'),('open','closed')],'transition')
            self.db.execute('UPDATE tickets135 SET phase=? WHERE token=?',(phase,token))
    def close(self):self.db.close()
