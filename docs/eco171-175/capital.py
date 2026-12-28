"""Static ECO171–173. No strategy import, exchange calls or changes to any paper ledger."""
from pathlib import Path
import json,csv,sys
from decimal import Decimal as D
from datetime import datetime
from zoneinfo import ZoneInfo
from collections import defaultdict
root=Path(__file__).resolve().parents[1]
def read(p):return json.loads((root/p).read_bytes(),parse_float=D)
def need(x,msg):
    if not x:raise ValueError(msg)
def eq(x,y):need(abs(D(x)-D(y))<D('1e-8'),'accounting')
def local(t):return datetime.fromtimestamp(t/1000,ZoneInfo('Europe/Vienna')).isoformat()
def source():
    paper=[]
    for h in (60,120,240,480):
        name='v12-algo-'+('paper' if h==60 else str(h))
        s=read('raw175/'+name+'.json')
        need(not s['live'] and s['observed_until']==1798465500000,'snapshot')
        files=[f for b in ('raw80','raw130') for f in (root/b/name).glob('*.json')]
        if h==120:files.append(root/'raw155/52287564082-1.json')
        if h==240:files.append(root/'raw160/delta.json')
        exits=sorted([x for f in files for x in read(f) if x['action']=='exit'],key=lambda x:x['at'])
        need(len(exits)==s['closed']==len(set(x['at'] for x in exits)),'coverage')
        eq(sum(x['net'] for x in exits),s['net'])
        for i,x in enumerate(exits,1):
            t=x['at']
            need(x['exit_time']==t+h*60000<=s['observed_until'],'interval')
            gross=x['qty']*(x['price']-x['entry'])
            eq(gross-x['funding']-x['entry_fee']-x['exit_fee'],x['net'])
            debit=(x['entry']*x['qty']+x['entry_fee']).quantize(D('0.00000001'))
            paper.append(dict(h=h,n=i,t=t,u=x['exit_time'],debit=debit,net=x['net'],fund=x['funding'],fees=x['entry_fee']+x['exit_fee']))
    key={(x['h'],x['n']):x for x in paper}
    l2=[]
    for x in read('rows170.json'):
        if x['status']!='paired':continue
        r=key[x['minutes'],x['n']]
        eq(r['net'],x['paper'])
        l2.append(dict(h=r['h'],n=r['n'],t=x['entry_ms'],u=x['exit_ms'],debit=D(x['entry_debit']),net=D(x['net']),fund=D(x['funding']),fees=D(x['fees'])))
    need(len(paper)==21 and len(l2)==17,'fixed sample')
    return paper,l2
def sweep(rows):
    # Cash deficit = committed entry debits minus prior realized results, with settlement timing explicit.
    peak=required=at_exit=0
    counts=defaultdict(int)
    times=sorted({x[k] for x in rows for k in ('t','u')} | {((x['t']//28800000)+1)*28800000 for x in rows if x['fund']})
    for a,b in zip(times,times[1:]):
        live=[x for x in rows if x['t']<=a<x['u']]
        done=sum(x['net'] for x in rows if x['u']<=a)
        now=sum(x['debit'] for x in live)
        if now>peak:peak,when=now,a
        at_exit=max(at_exit,now-done)
        interim=0
        for x in live:
            ts=((x['t']//28800000)+1)*28800000
            if x['fund']:
                need(ts<=x['u']<ts+28800000,'funding grid')
                if ts<=a:interim+=x['fund']
        required=max(required,now-done+interim)
        counts[len(live)]+=b-a
    return dict(count=len(rows),starts=len(set(x['t'] for x in rows)),peak=peak,peak_start=local(when),
                min_initial_at_exit=at_exit,min_initial=required,net=sum(x['net'] for x in rows),
                fees=sum(x['fees'] for x in rows),funding=sum(x['fund'] for x in rows),
                overlap_hours=D(sum(v for k,v in counts.items() if k>=2))/3600000,
                active_hours=D(sum(v for k,v in counts.items() if k>=1))/3600000)
def report():
    paper,l2=source()
    out={}
    for name,rows in [('paper',paper),('l2_subset',l2)]:
        out[name]={}
        for hs in ((60,),(120,),(240,),(480,),(120,240),(60,120,240,480)):
            out[name]['+'.join(map(str,hs))]=sweep([x for x in rows if x['h'] in hs])
    a,b=[{x['t']:x for x in paper if x['h']==h} for h in (120,240)]
    shared=sorted(set(a)&set(b))
    matched=[dict(time=local(t),paper120=a[t]['net'],paper240=b[t]['net'],difference=b[t]['net']-a[t]['net']) for t in shared]
    out['matched']=matched
    out['common']={str(h):sum(z[t]['net'] for t in shared) for h,z in [(120,a),(240,b)]}
    out['common_l2']={}
    for h,z in [(120,a),(240,b)]:
        eligible=[x for x in l2 if x['h']==h and x['n'] in {z[t]['n'] for t in shared}]
        need(len(eligible)==4 and [x['n'] for x in eligible]==[z[t]['n'] for t in shared[:4]],'different subset')
        out['common_l2'][str(h)]=sum(x['net'] for x in eligible)
    out['release']=False
    return out
if __name__=='__main__':print(json.dumps(report(),default=str,indent=2))
