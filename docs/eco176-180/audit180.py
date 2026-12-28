"""Static audit. No remote access, order interfaces or strategy imports."""
import csv,json,sys,statistics
from pathlib import Path
from decimal import Decimal as D
from datetime import datetime
root=Path(__file__).resolve().parents[1]
def read(p):return json.loads((root/p).read_bytes(),parse_float=D)
def check(b):
    if not b:raise ValueError("inconsistent evidence")
def ms(t):
    check(t.startswith("2026-12-") and t.endswith("Z"))
    return int(datetime.fromisoformat(t).timestamp()*1000)
def rows(name):
    with (root/name).open() as f:return [x for x in csv.DictReader(f) if x['minutes'] in ('120','240')]
def audit():
    jobs=read('raw180/job.json')
    refs=read('raw180/refs.json')
    rules=read('raw180/rules.json')
    book={(x['minutes'],x['n']):x for x in rows('ALGO170.csv')}
    clocks=[]
    amounts=[]
    for h in ('120','240'):
        extra='raw155/52287564082-1.json' if h=='120' else 'raw160/delta.json'
        files=[extra]+[f for k in ('raw80','raw130') for f in (root/k/('v12-algo-'+h)).glob('*.json')]
        paper={x['at']:x for f in files for x in read(f) if x['action']=='exit'}
        for r in rows('ALGO165.csv'):
            if r['minutes']!=h:continue
            n=r['n']
            p=paper.pop(int(r['entry_ms']))
            x=book.pop((h,n))
            paired=x['status']=='paired'
            check(paired or (x['status']=='missing' and p['at']==1798449300000))
            for side in ('entry','exit'):
                j=r[side+'_job']
                t=int(r[side+'_ms'])
                a,b,c=map(ms,jobs.pop(j))
                rule=rules[refs[j]+'_'+h]
                check(rule['lines']==['BAR=900000','    end=(int(time.time()*1000)-90000)//BAR*BAR',"    state['observed_until']=end"])
                check(t+990000<=a<b<c==int(r[side+'_log']))
                lag=int(x[side+'_ms'])-c if paired else None
                check(lag is None or lag>1000)
                clocks.append(dict(minutes=h,n=n,side=side,job=j,model_ms=t,bar_ms=900000,buffer_ms=90000,
                   residual_ms=a-t-990000,setup_ms=b-a,command_ms=c-b,total_ms=c-t,book_after_log_ms=lag))
            if paired:
                q=D(x['lots'])*10
                entry=q*p['entry']-D(x['buy'])
                exit=D(x['sell'])-q*p['price']
                size=(q-p['qty'])*(p['price']-p['entry'])
                cost=p['entry_fee']+p['exit_fee']+p['funding']-D(x['fees'])-D(x['funding'])
                check(abs(p['net']+entry+exit+size+cost-D(x['net']))<D('1e-8'))
                amounts.append(dict(h=h,n=n,paper=p['net'],entry=entry,exit=exit,size=size,cost_change=cost,
                    fees=D(x['fees']),funding=D(x['funding']),net=D(x['net'])))
        check(not paper)
    check(not jobs and not book and len(clocks)==22 and len(amounts)==9)
    totals={}
    cross=read('verify180/job.json')
    for h in ('120','240'):
        subset=[x for x in amounts if x['h']==h]
        totals[h]={k:sum(x[k] for x in subset) for k in list(subset[0])[2:]}
        for side in ('entry','exit'):
            z=[x for x in clocks if x['minutes']==h and x['side']==side]
            med={k:statistics.median(x[k] for x in z) for k in ('residual_ms','setup_ms','command_ms','total_ms')}
            prefix=h+('_in' if side=='entry' else '_out')
            check(med['residual_ms']+90000==cross[prefix+'_obs_first'][2])
            check(med['total_ms']==read('verify180/result.json')['metrics_ms'][prefix+'_to_log'][2])
            totals[h][side+'_medians']=med
        for label in ('entry','exit'):
            totals[h][label+'_first_to_log_ms']=statistics.median(x['setup_ms']+x['command_ms'] for x in clocks if x['minutes']==h and x['side']==label)
    return clocks,totals
if __name__=='__main__':
    clocks,totals=audit()
    if '--csv' in sys.argv:
        w=csv.DictWriter(sys.stdout,fieldnames=clocks[0],lineterminator='\n')
        w.writeheader()
        w.writerows(clocks)
    else:print(json.dumps(totals,default=str,indent=2))
