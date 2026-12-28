"""ECO180 independent clock and capital audit. python -B verify180/check.py"""
import csv, gzip, json, statistics
from datetime import datetime
from pathlib import Path
from decimal import Decimal as D
base=Path(__file__).resolve().parents[1]
def read(p): return json.loads((base/p).read_bytes(),parse_float=D)
def ms(iso):
    assert iso.startswith('2026-12-') and iso.endswith('Z')
    return int(datetime.fromisoformat(iso[:19]+'+00:00').timestamp())*1000+int(iso[20:23])
logs={}
for f in ['entries','logs','otherlogs']:
    for e in read('raw165/'+f+'.json'):
        stamp,tag,data=e['line'].split(' ',2)
        if tag not in ('ALGO_120_PAPER','ALGO_240_PAPER'):continue
        d=json.loads(data,parse_float=D)
        assert not d['live'] and d['market']=='ALGO-USDT-SWAP'
        h=int(tag.split('_')[1])
        pos=d['position']
        k=h,d['closed']+int(bool(pos)),'in' if pos else 'out'
        assert k not in logs
        logs[k]=(ms(stamp),d['observed_until'],ms(e['cmd']) if e.get('cmd') else None,pos,d['net'])
def overlap(rows):
    points=sorted(set(t for a,b,v in rows for t in (a,b)))
    active=both=peak=0
    for a,b in zip(points,points[1:]):
        costs=[v for t,u,v in rows if t<=a<u]
        peak=max(peak,sum(costs))
        if costs:active+=b-a
        if len(costs)>1:both+=b-a
    return dict(count=len(rows),active_ms=active,shared_ms=both,peak=str(peak))
def check_book(t,fill,buy,h):
    folder=('raw120' if buy else 'raw125') if h==240 else 'raw165/books'
    file=base/f'{folder}/{t}.gz'
    with gzip.open(file) as data:
        prior=0
        for line in data:
            tick=json.loads(line)
            assert tick['instId']=='ALGO-USDT-SWAP'
            cur=int(tick['ts'])
            assert prior<=cur
            if cur>fill:
                assert prior==fill
                return
            assert cur<=t+1000 or cur==fill
            prior=cur
    raise ValueError('incomplete L2 segment')
l2={(int(r['minutes']),int(r['n'])):r for r in csv.DictReader((base/'ALGO170.csv').open())}
paper=[];replay=[];values={}
def add(metric,x): values.setdefault(metric,[]).append(x)
for h,N,extra in [(120,6,'raw155/52287564082-1.json'),(240,5,'raw160/delta.json')]:
    files=[extra]+[p for f in ('raw80','raw130') for p in (base/f/f'v12-algo-{h}').glob('*.json')]
    exits=sorted([x for p in files for x in read(p) if x['action']=='exit'],key=lambda x:x['at'])
    assert len(exits)==N
    net=D(0)
    for i,x in enumerate(exits,1):
        a,b=x['at'],x['exit_time']
        assert b-a==h*60000
        paper.append((a,b,round(x['entry']*x['qty']+x['entry_fee'],8)))
        r=l2[h,i]
        for side,t in [('in',a),('out',b)]:
            logged,obs,cmd,pos,total=logs.pop((h,i,side))
            if side=='in':assert pos['at']==a and pos['entry']==x['entry']
            else:net+=x['net']
            assert abs(total-net)<D('1e-8') and obs==t+900000 and logged>obs
            key=f'{h}_{side}_'
            add(key+'to_log',logged-t)
            add(key+'obs_to_log',logged-obs)
            if cmd:
                assert logged>=cmd>obs
                add(key+'cmd_to_log',logged-cmd)
                add(key+'obs_to_cmd',cmd-obs)
                add('240_cmd_to_log',logged-cmd)
            if r['status']=='paired':
                fill=int(r['entry_ms' if side=='in' else 'exit_ms'])
                assert fill>logged+1000
                check_book(logged,fill,side=='in',h)
                add(key+'to_book',fill-t)
                add(key+'log_to_book',fill-logged)
            else: assert i==N and r['status']=='missing'
        if r['status']=='paired':
            cost=D(r['buy'])*D('1.0007')
            assert cost==D(r['entry_debit'])
            replay.append((int(r['entry_ms']),int(r['exit_ms']),cost))
assert not logs and len(replay)==9
print(json.dumps(dict(metrics_ms={k:[len(v),min(v),statistics.median(v),max(v)] for k,v in values.items()},paper=overlap(paper),L2=overlap(replay)),indent=2))
