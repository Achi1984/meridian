"""ECO138. Synthetic only, integer monetary units. No broker or clock."""
import json,sqlite3
from dataclasses import dataclass,asdict
def need(test,why):
    if not test:raise ValueError(why)
def natural(v):return type(v)==int and 0<v<2**60
def text(s):return type(s)==str and bool(s.strip())
@dataclass(frozen=True)
class Request:
    token:str
    account:str
    coin:str
    event:int
    side:int
    lots:int
    unit:int
    loss:int
    fee:int
class Pool:
    def __init__(self,path,gross,coin,group,risk,groups):
        need(all(map(natural,(gross,coin,group,risk))) and groups and all(text(k) and k.isupper() and text(v) for k,v in groups.items()),'policy')
        self.spec=json.dumps([gross,coin,group,risk,groups],sort_keys=True)
        self.db=sqlite3.connect(path)
        try:
            with self.db:
                self.db.execute('BEGIN IMMEDIATE')
                self.db.execute('CREATE TABLE IF NOT EXISTS limits140(id INTEGER PRIMARY KEY, policy TEXT)')
                self.db.execute('INSERT OR IGNORE INTO limits140 VALUES(1,?)',(self.spec,))
                self.db.execute('CREATE TABLE IF NOT EXISTS orders140(id TEXT PRIMARY KEY, request TEXT, filled INTEGER, canceled INTEGER, sold INTEGER, exiting INTEGER, cycle TEXT)')
                self.db.execute('CREATE TABLE IF NOT EXISTS messages140(id TEXT PRIMARY KEY, payload TEXT)')
                self._state()
        except Exception:
            self.db.close()
            raise
    def close(self):self.db.close()
    def _state(self):
        need(self.db.execute('SELECT policy FROM limits140 WHERE id=1').fetchone()==(self.spec,),'policy mismatch')
        gross,coin,group,risk,groups=json.loads(self.spec)
        nominal=reserved=0
        by_coin={};by_group={};events=set()
        records={}
        for key,body,f,c,s,e,cycle in self.db.execute('SELECT * FROM orders140'):
            r=Request(**json.loads(body))
            need(key==r.token and text(key) and text(r.account) and r.coin in groups,'identity')
            need(natural(r.event) and r.event<1798758000000 and type(r.side)==int and r.side in (-1,1),'event')
            need(all(map(natural,(r.lots,r.unit,r.loss,r.fee))) and all(type(v)==int and v>=0 for v in (f,c,s,e)),'amount')
            need(f+c<=r.lots and s+e<=f,'invalid quantity')
            event=(r.coin,r.event,r.side)
            need(event not in events,'shared signal')
            events.add(event)
            pending=r.lots-f-c
            opened=f-s
            lots=pending+opened
            n=lots*r.unit
            nominal+=n+lots*r.fee
            reserved+=lots*(r.loss+r.fee)
            by_coin[r.coin]=by_coin.get(r.coin,0)+n
            g=groups[r.coin]
            by_group[g]=by_group.get(g,0)+n
            need(bool(e)==bool(cycle),'cycle')
            records[key]=dict(cycle=cycle,pending=pending,open=opened,exit_pending=e,filled=f,canceled=c,sold=s)
        need(nominal<=gross and reserved<=risk,'pool')
        need(max(by_coin.values(),default=0)<=coin and max(by_group.values(),default=0)<=group,'concentration')
        return dict(gross_with_fee=nominal,risk=reserved,orders=records)
    def state(self):
        with self.db:
            self.db.execute('BEGIN')
            return self._state()
    def apply(self,message,token,action,qty=0,request=None,cycle=None):
        need(text(message) and text(token) and type(qty)==int,'message')
        raw=json.dumps(asdict(request),sort_keys=True) if request is not None else None
        payload=json.dumps([token,action,qty,raw,cycle])
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            before=self._state()['orders']
            previous=self.db.execute('SELECT payload FROM messages140 WHERE id=?',(message,)).fetchone()
            if previous:
                need(previous==(payload,),'message collision')
                return False
            if action in ('exit_fill','exit_cancel_ack'):
                need(text(cycle) and before.get(token,{}).get('cycle')==cycle,'wrong exit')
            else:
                need(cycle is None,'unexpected cycle')
                cycle=before.get(token,{}).get('cycle')
            if action=='reserve':
                need(token not in before and request is not None and qty==0,'reserve')
                self.db.execute('INSERT INTO orders140 VALUES(?,?,0,0,0,0,NULL)',(token,raw))
            else:
                need(token in before and raw is None,'unknown')
                x=before[token]
                f,c,s,e=(x[k] for k in ('filled','canceled','sold','exit_pending'))
                if action=='entry_fill':
                    need(0<qty<=x['pending'],'overfill')
                    f+=qty
                elif action=='cancel_request':
                    need(qty==0 and x['pending']>0,'pending')
                elif action=='cancel_ack':
                    need(qty==f and x['pending']>0,'reconcile cumulative fill first')
                    c+=x['pending']
                elif action=='exit_request':
                    need(not e and 0<qty<=x['open'],'exit size')
                    e+=qty
                    cycle=message
                elif action=='exit_fill':
                    need(0<qty<=e,'unmatched exit')
                    e-=qty;s+=qty
                elif action=='exit_cancel_ack':
                    need(qty==s and e>0,'reconcile cumulative exit first')
                    e=0
                else:raise ValueError('action')
                self.db.execute('UPDATE orders140 SET filled=?,canceled=?,sold=?,exiting=?,cycle=? WHERE id=?',(f,c,s,e,cycle if e else None,token))
            self._state()
            self.db.execute('INSERT INTO messages140 VALUES(?,?)',(message,payload))
            return True
