"""ECO143. Synthetic only, integer monetary units. No broker or clock."""
import json,sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo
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
                self.db.execute('CREATE TABLE IF NOT EXISTS limits145(id INTEGER PRIMARY KEY, policy TEXT)')
                self.db.execute('INSERT OR IGNORE INTO limits145 VALUES(1,?)',(self.spec,))
                self.db.execute('CREATE TABLE IF NOT EXISTS orders145(id TEXT PRIMARY KEY, request TEXT, filled INTEGER, canceled INTEGER, sold INTEGER, exiting INTEGER, cycle TEXT)')
                self.db.execute('CREATE TABLE IF NOT EXISTS messages145(id TEXT PRIMARY KEY, payload TEXT)')
                self.db.execute('CREATE TABLE IF NOT EXISTS charges145(id TEXT PRIMARY KEY, ts INTEGER, day TEXT, drag TEXT)')
                self._state()
        except Exception:
            self.db.close()
            raise
    def close(self):self.db.close()
    def _state(self):
        need(self.db.execute('SELECT policy FROM limits145 WHERE id=1').fetchone()==(self.spec,),'policy mismatch')
        gross,coin,group,risk,groups=json.loads(self.spec)
        nominal=reserved=0
        by_coin={};by_group={};events=set()
        records={}
        for key,body,f,c,s,e,cycle in self.db.execute('SELECT * FROM orders145'):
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
            nominal+=n+(lots+pending)*r.fee
            reserved+=lots*(r.loss+r.fee)+pending*r.fee
            by_coin[r.coin]=by_coin.get(r.coin,0)+n
            g=groups[r.coin]
            by_group[g]=by_group.get(g,0)+n
            need(bool(e)==bool(cycle),'cycle')
            records[key]=dict(cycle=cycle,pending=pending,open=opened,exit_pending=e,filled=f,canceled=c,sold=s)
        need(nominal<=gross and reserved<=risk,'pool')
        need(max(by_coin.values(),default=0)<=coin and max(by_group.values(),default=0)<=group,'concentration')
        last=self.db.execute('SELECT day,ts FROM charges145 ORDER BY ts DESC LIMIT 1').fetchone()
        day,ts=last or (None,0)
        spent=sum(int(v) for v, in self.db.execute('SELECT drag FROM charges145 WHERE day=?',(day,)))
        return dict(gross_with_fee=nominal,risk=reserved,orders=records,day=day,last=ts,
                    used=spent,remaining=risk-reserved-spent,coins=by_coin,groups=by_group)
    def state(self):
        with self.db:
            self.db.execute('BEGIN')
            return self._state()
    def apply(self,message,token,action,qty=0,request=None,cycle=None,*,ts,fee=None,gross=None,funding=0):
        need(text(message) and text(token) and type(qty)==int,'message')
        raw=json.dumps(asdict(request),sort_keys=True) if request is not None else None
        need(type(ts)==int and 1767222000000<=ts<1798758000000,'date')
        day=datetime.fromtimestamp(ts/1000,ZoneInfo('Europe/Vienna')).date().isoformat()
        need(type(funding)==int and (not funding or action=='funding'),'funding')
        if action in ('entry_fill','exit_fill'):
            need(type(fee)==int and fee>=0,'actual fee required')
        else:need(fee is None,'unexpected fee')
        if action=='exit_fill':need(type(gross)==int,'gross required')
        else:need(gross is None,'unexpected gross')
        drag=(fee or 0)+max(0,-(gross or 0))+max(0,funding)
        payload=json.dumps([token,action,qty,raw,cycle,ts,fee,gross,funding])
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            current=self._state()
            before=current['orders']
            previous=self.db.execute('SELECT payload FROM messages145 WHERE id=?',(message,)).fetchone()
            if previous:
                need(previous==(payload,),'message collision')
                return False
            need(ts>=current['last'],'out of order')
            if action in ('exit_fill','exit_cancel_ack'):
                need(text(cycle) and before.get(token,{}).get('cycle')==cycle,'wrong exit')
            else:
                need(cycle is None,'unexpected cycle')
                cycle=before.get(token,{}).get('cycle')
            if action=='reserve':
                need(token not in before and request is not None and qty==0,'reserve')
                need(1767222000000<=request.event<=ts,'signal date')
                self.db.execute('INSERT INTO orders145 VALUES(?,?,0,0,0,0,NULL)',(token,raw))
            else:
                need(token in before and raw is None,'unknown')
                x=before[token]
                f,c,s,e=(x[k] for k in ('filled','canceled','sold','exit_pending'))
                if action=='entry_fill':
                    need(0<qty<=x['pending'],'overfill')
                    f+=qty
                elif action=='funding':
                    need(qty==0 and x['open']>0,'no holding')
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
                self.db.execute('UPDATE orders145 SET filled=?,canceled=?,sold=?,exiting=?,cycle=? WHERE id=?',(f,c,s,e,cycle if e else None,token))
            self.db.execute('INSERT INTO charges145 VALUES(?,?,?,?)',(message,ts,day,str(drag)))
            after=self._state()
            if action=='reserve':need(after['remaining']>=0,'daily risk')
            self.db.execute('INSERT INTO messages145 VALUES(?,?)',(message,payload))
            return True
