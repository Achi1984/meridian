from replay import exact,D,read,root,need
from datetime import datetime
import hashlib,json
def stamp(file,state):
    t,label,body=(root/'raw120'/file).read_text().split(' ',2)
    need(label=='ALGO_240_PAPER' and json.loads(body,parse_float=D)==state,'log mismatch')
    return int(datetime.fromisoformat(t).timestamp()*1000)
def verify():
    a=exact('raw120/algo.json')
    b=exact('raw120/previous.json')
    p=a['position']
    t=p['at']
    first=stamp('prior.log',b)
    posted=stamp('entry.log',a)
    need(not b['position'] and b['next']==t and t<=first<posted<1798758000000 and a['next']==t+900000,'entry')
    need(abs(p['qty']*p['entry']-1000)<D('1e-8') and abs(b['cash']-p['entry_fee']-a['cash'])<D('1e-8'),'cash')
    rows=read('results120.json')
    need(len(rows)==22 and all(r['fill'] is None for r in rows),'scope')
    lookup={(r['symbol'],r['n']):r for r in rows}
    keys=set()
    for symbol,file in [('ALGO','independent120/results.txt'),('WLD','check120/results.txt')]:
        for line in (root/file).read_text().splitlines():
            n,stage,*v=line.split()
            r=lookup[symbol,int(n)]
            tag={'inputs_by':'early','entry_print':'late','signal_observed_ms':'early','entry_receipt_ms':'late'}[stage]
            x=r[tag]
            if symbol=='ALGO':
                lots,ts,cash,balance=v
                need(D(cash)==D(x['with_fee'])==1000-D(balance),'cash difference')
            else:
                side,lots,start,ts,price=v
                need(int(side)==r['side'] and int(start)==x['t']+1000 and D(price)==D(x['price']),'VWAP difference')
            need(int(ts)==x['book'] and int(lots)==r['lots'],'quote difference')
            keys.add((symbol,int(n),tag))
    need(keys=={(s,i,k) for s,indices in [('ALGO',[1,2,3,4]),('WLD',[5,6,16])] for i in indices for k in ['early','late']},'external coverage')
    demo=exact('raw120/demo.json')
    need(demo==exact('raw115/demo.json') and demo['balance']==100000+sum(x['realizedPnl'] for x in demo['trades']),'demo')
    need(hashlib.sha256((root/'raw105/freeze-183/freeze.json').read_bytes()).hexdigest()=='839b9264ba5d11698433c5faf2b667fe0f015256952c5dddc0fb204315aa4dde','freeze')
    return dict(model=t,first_ms=first-t,posted_ms=posted-t,actual_receipt=None,rechecked=len(keys),gold_financing=None,release=False)
if __name__=='__main__':print(json.dumps(verify()))
