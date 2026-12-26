"""Offline M19.64 single-slot acceptance harness. Never connects to an exchange."""
import json,math
from research import guard,M,trade
from ledger import LOCK
def choose(entry,c210,c240,start,decision,o0,o4):
    # No extension on stale, unavailable, zero or non-finite contract counts.
    guard(start,decision)
    if decision!=start+240*M:raise ValueError('decision clock')
    for item,t in ((o0,start-5*M),(o4,decision-5*M)):
        if not item or item[0]!=t or not math.isfinite(item[1]) or item[1]<=0:return 240
    if not all(math.isfinite(x) and x>0 for x in (entry,c210,c240)):raise ValueError('price')
    return 480 if c240>entry and c240>c210 and o4[1]>o0[1] else 240

def allowed(t):
    guard(t)
    return t% (15*M)==0 and t+480*M<LOCK

def check(data,r,oi,book):
    state={'cash':1000.,'free':0,'seen':[]}
    accepted=[]
    for t,(_,b) in sorted(data.items()):
        for copy in range(2):
            if not allowed(t) or t in state['seen']:continue
            state['seen'].append(t)
            if t+5*M<state['free']:continue
            state['position']={'entry':b[5]['open'],'t':t,'size':min(1000.,state['cash'])}
            state=json.loads(json.dumps(state))
            pos=state.pop('position')
            end=choose(pos['entry'],b[209]['close'],b[239]['close'],pos['t'],t+240*M,
                       (t-5*M,oi[t][0]),(t+235*M,oi[t][2]))
            while not b[end]['volume']:end+=1
            guard(t+end*M)
            a,_=trade(t,b,r,(5,end,end,1.),7,pos['size'])
            if end!=book[t]['end'] or abs(a['net']-book[t]['net'])>1e-8:raise ValueError(t)
            accepted.append(t)
            state['free']=t+end*M
            state['cash']+=a['net']
    if accepted!=sorted(book):raise ValueError('slot')
    print('paper replay',len(accepted),state['cash'])
