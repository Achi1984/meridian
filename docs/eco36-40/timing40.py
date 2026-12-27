"""Reconcile recorded events only. No generation of new signals."""
from pathlib import Path
import hashlib,sys,json,zipfile,statistics
from datetime import datetime,timezone
from decimal import Decimal as D
import independent37
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'end35'))
import verify35 as v
T=ROOT/'tape40'
BAR=900000
def ms(iso):
    d=datetime.fromisoformat(iso)
    return int(d.timestamp())*1000+d.microsecond//1000

def checkfiles():
    for line in v.read(ROOT/'tape40.sha256','ed8f7a0432ea1e03b5633eabfb92d521ea92cab9938453155321aefae8db2100').splitlines():
        h,f=line.split()
        with (T/f).open('rb') as data:v.check(hashlib.file_digest(data,'sha256').hexdigest()==h)

def prints(symbol):
    for p in sorted(T.glob(symbol+'-USDT-SWAP-trades-*.zip')):
        with zipfile.ZipFile(p) as z:
            f=z.open(p.stem+'.csv')
            next(f)
            for raw in f:
                name,ident,side,price,qty,time,*_=raw.split(b',')
                v.check(name.decode()==symbol+'-USDT-SWAP' and 1796083200000<=int(time)<1798758000000)
                yield int(time),int(ident),price.decode(),qty.decode()

def algo():
    jobs=json.load(open(ROOT/'proof/logs.json'))
    done={x[0]:x[1:] for x in json.load(open(T/'completion.json'),parse_float=D)}
    # Archive +15m opens and closes. Only four previously recorded entry checks.
    bars={}
    for p in T.glob('bars*.json'):
        for r in json.load(open(p))['data']:
            t=int(r[0])
            v.check(r[-1]=='1' and 1796083200000<=t<1798758000000 and bars.get(t,r)==r)
            bars[t]=r
    refs=[r for r in v.rebuild()[0] if r['instrument']==v.A]
    ends={ms(r['model_start'])-BAR for r in refs}
    trades={}
    for t,ident,px,qty in prints('ALGO'):
        at=t-t%BAR
        if at not in ends:continue
        row=trades.setdefault(at,[t,t,D(px),D(px),D(0)])
        v.check(t>=row[1])
        row[1]=t
        row[2]=max(row[2],D(px))
        row[3]=D(px)
        row[4]+=D(qty)
    result=[]
    for run,job,first,cmd,rev in jobs:
        end,boundary,mark,closed=done[run]
        start=boundary-BAR
        ref=next(r for r in refs if ms(r['reference_utc'])==ms(cmd))
        v.check(ms(ref['model_start'])+(0 if ref['leg']=='entry' else 16*BAR)==start)
        v.check(ms(cmd)>=boundary+90000 and ms(end)>=ms(cmd) and D(bars[start][4])==mark)
        line=dict(n=ref['number'],leg=ref['leg'],at=start,cmd=ms(cmd),result=ms(end),
                  wait_ms=ms(cmd)-start,process_ms=ms(end)-ms(cmd),mark=mark)
        if ref['leg']=='entry':
            b=bars[start-BAR]
            prev=[D(bars[start-i*BAR][5]) for i in range(2,98)]
            trigger=D(b[2])>=D('1.02')*D(bars[start-4*BAR][1]) and D(b[4])<D(b[1]) and D(b[4])<=D('.995')*D(b[2]) and D(b[5])>=D('1.5')*statistics.median(prev)
            tape=trades[start-BAR]
            line.update(rule_matches=trigger,last_print=tape[1],tape_matches=tape[2:]==[D(b[i]) for i in (2,4,5)])
        result.append(line)
    return result

def wld():
    other=independent37.run(T)
    rows=json.load(open(ROOT/'input/wld.json'),parse_float=D)['accounts']['baseline']['ledger']
    hits={}
    windows={}
    for i,r in enumerate(rows,1):
        start=r['exit_bar_ms']
        windows[start]=i
        hits[i]=dict(n=i,signal=r['signal_observed_ms'],received=r['entry_receipt_ms'],
                     reason=r['reason'],exit_received=r['exit_receipt_ms'],stop=None,target=None)
    for t,ident,px,_ in prints('WLD'):
        i=windows.get(t-t%1800000)
        if not i:continue
        r=rows[i-1]
        delta=(D(px)-r['entry_fill'])*r['side']
        kind='stop' if delta<=-D('.02')*r['entry_fill'] else 'target' if delta>=D('.06')*r['entry_fill'] else None
        if kind and (hits[i][kind] is None or t<hits[i][kind]):
            hits[i][kind]=t
            hits[i][kind+'_print']=[ident,D(px)]
    for i,row in hits.items():
        event=row.get(row['reason'])
        v.check(event==other[i])
        if row['reason']!='time':
            v.check(event is not None)
            row['delta_signal_ms']=event-row['signal']
            row['lag_ms']=row['exit_received']-event
    return list(hits.values())
def run():
    checkfiles()
    v.run()
    return dict(algo=algo(),wld=wld())
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))
