"""M19.79–88 isolated public-data simulator, no exchange order interface."""
from datetime import datetime,timezone
import json,math,sys,time,copy
from pathlib import Path
M=60000
Q=15*M
LOCK=1798758000000
FEE=.0007
NAMES=('Control','OI','Adaptive')

def clock():return time.time_ns()//1000000
def guard(now):
    if max(clock(),now)>=LOCK:raise ValueError('2027 locked')
def iso(ms):return datetime.fromtimestamp(ms/1000,timezone.utc).isoformat()
def start(now):
    guard(now)
    return dict(schema='ALGO-199.1',started=now,last=0,seen=0,paused=False,
                accounts={name:dict(cash=1000.,position=None,trades=[]) for name in NAMES},signals=[])
def price(levels,qty):
    left=qty;total=0.
    for p,q in levels:
        if not (0<p<math.inf and 0<q<math.inf):raise ValueError('bad depth')
        take=min(q,left)
        left-=take;total+=p*take
        if left<=1e-8:return total/qty
    return None

def buy(s,cash):
    unit=s['ct_val']
    cap=min(cash,1000.)/(1+FEE)
    lots=math.floor(cap/s['ask']/unit)
    while lots>0:
        q=lots*unit
        avg=price(s['asks'],q)
        if avg is None:return None
        if q*avg<=cap:return q,avg
        lots-=1
    return None

def decides(name,p,c,k,o):
    if k==240:
        a,b=p['initial_oi'],o
        return name!='Control' and all(v is not None and 0<v<math.inf for v in (a,b)) and b>a and c[k]>max(p['ask'],c[k-30])
    return k<480 and (name=='OI' or (c[k]>=p['ask'] and c[k]>c[k-30]))

def service(a,name,s):
    p=a['position']
    if not p:return
    t=p['signal'];now=s['now']
    if now<t+p['due']*M:return
    k=p['due']
    # A missed decision never creates an imaginary fill or a retroactive extension.
    c={j:s['closes'].get(t+j*M) for j in (k,k-30)}
    o=s['oi'].get(t+235*M)
    if k==240:p['decision_oi']=o
    if (k<480 and now<t+(k+15)*M and all(x and 0<x<math.inf for x in c.values())
        and decides(name,p,c,k,o)):
        p['due']=480 if name=='OI' else k+60
        return
    bid=price(s['bids'],p['qty'])
    if bid is None:
        p['warning']='insufficient bid depth'
        return
    q=p['qty']
    events=[]
    for ts,rate in sorted(s['funding'].items()):
        if p['entry']<ts<=now:
            mark=s['closes'].get(ts//Q*Q)
            if not mark or not math.isfinite(rate):raise ValueError('funding gap')
            events.append([ts,mark,rate])
    # OKX ALGO 8-hour slots. Do not silently drop a missing settlement.
    expected=range((p['entry']//(480*M)+1)*480*M,now+1,480*M)
    if any(not any(abs(ts-x)<M for ts,_,_ in events) for x in expected):
        p['warning']='funding pending'
        return
    funding=-q*sum(m*r for _,m,r in events)
    fees=FEE*q*(p['ask']+bid)
    net=q*(bid-p['ask'])+funding-fees
    if not math.isfinite(net):raise ValueError('nonfinite')
    a['cash']+=net
    a['trades'].append(dict(**p,exit=now,bid=bid,fees=fees,funding=funding,events=events,net=net,
                            exit_spread=s['spread_bps'],late_ms=now-t-k*M))
    a['position']=None

def tick(previous,s):
    now=s['now'];guard(now)
    t=s['t']
    st=copy.deepcopy(previous)
    if st['schema']!='ALGO-199.1' or set(st['accounts'])!=set(NAMES) or st['paused']:raise ValueError('state')
    if now<st['last'] or t!=now//Q*Q or not 0<=now-s['quote_ms']<=10000:raise ValueError('clock')
    if not (0<s['bid']<=s['ask']<math.inf and s['ct_val']>0):raise ValueError('book')
    for name in NAMES:
        a=st['accounts'][name]
        if abs(a['cash']-1000-sum(x['net'] for x in a['trades']))>1e-7:raise ValueError('ledger')
        service(a,name,s)
    if t>st['seen'] and t>=st['started'] and s['signal'] and now>=t+5*M:
        row={'t':t,'at':now,'spot':s['spot'],'perp':s['perp']}
        for name,a in st['accounts'].items():
            if now>=t+6*M or s['quote_ms']<t+5*M:row[name]='missed'
            elif t+540*M>=LOCK:row[name]='year lock'
            elif a['position']:row[name]='occupied'
            elif s.get('errors'):row[name]='data gap'
            else:
                fill=buy(s,a['cash'])
                if fill:
                    q,ask=fill
                    a['position']=dict(signal=t,entry=now,ask=ask,qty=q,due=240,initial_oi=s['oi'].get(t-5*M),
                                       entry_spread=s['spread_bps'])
                    row[name]='filled'
                else:row[name]='depth'
        st['signals'].append(row)
        st['seen']=t
    if not s['signal'] and not s.get('errors'):st['seen']=max(st['seen'],t)
    st['last']=now
    st['market']={k:s.get(k) for k in ('t','signal','quote_ms','bid','ask','spread_bps','spot','perp','errors')}
    st['market']['oi_time']=max(s['oi'],default=None)
    return st

def dashboard(st):
    lines=['# ALGO · Paper M19.79–88','',f"Stand {iso(st['last'])} · Start {iso(st['started'])} · nur Simulation",
        '', '| Konto | Realisierter Stand USDT | Netto USDT | Abschlüsse | Position |','|---|---:|---:|---:|---|']
    for name in NAMES:
        a=st['accounts'][name];p=a['position']
        status=f"{p['qty']} ALGO · Prüfung {iso(p['signal']+p['due']*M)}" if p else 'frei'
        if p and p.get('warning'):status+=' · '+p['warning']
        lines.append(f"| {name} | {a['cash']:.2f} | {a['cash']-1000:+.2f} | {len(a['trades'])} | {status} |")
    q=st['market']
    lines+=['',f"Letzte Viertelstunde bis {iso(q['t'])} · Spread {q['spread_bps']:.2f} bp · Signale {len(st['signals'])}",
            str(q.get('errors') or ''),'','Keine offenen Gewinne eingerechnet. Sperre ab 31.12.2026 23:00 UTC.']
    return '\n'.join(lines)+'\n'

def run(folder,init=False):
    from feeds import snapshot
    guard(clock())
    folder.mkdir(exist_ok=True,parents=True)
    file=folder/'state.json'
    if init and file.exists():raise ValueError('already initialized')
    st=start(clock()) if init else json.loads(file.read_text())
    if st['paused']:raise ValueError('paused')
    s=snapshot(strict=init)
    st=tick(st,s)
    if s['signal'] and s['t']>=st['started'] and s['now']<s['t']+5*M and st['seen']<s['t']:
        time.sleep(max(0,(s['t']+5*M+1000-clock())/1000))
        guard(clock())
        st=tick(st,snapshot(strict=False))
    guard(clock())
    content=json.dumps(st,allow_nan=False,indent=2)+'\n'
    tmp=file.with_suffix('.tmp')
    tmp.write_text(content)
    tmp.replace(file)
    (folder/'README.md').write_text(dashboard(st))
    print(dashboard(st))
if __name__=='__main__':run(Path(sys.argv[1]),sys.argv[2:]==['--init'])
