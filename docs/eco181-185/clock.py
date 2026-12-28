"""Compare scheduled trigger, runner output and the preceding ledger checkpoint."""
import json,csv,sys
from pathlib import Path
from statistics import median
from datetime import datetime
root=Path(__file__).resolve().parents[1]
def read(n):return json.loads((root/n).read_bytes())
def need(x):
    if not x:raise ValueError('inconsistent clock evidence')
def ts(s):
    d=datetime.fromisoformat(s)
    need(s.startswith('2026-12-') and s.endswith('Z'))
    return int(d.timestamp())*1000+d.microsecond//1000
def run():
    prev,trig,cron,src=[read('raw185/'+n+'.json') for n in ('prev','triggers','schedules','sources')]
    jobs,refs,rules=[read('raw180/'+n+'.json') for n in ('job','refs','rules')]
    out=[]
    with (root/'ALGO180.csv').open() as f:
        for r in csv.DictReader(f):
            j,h,t=r['job'],r['minutes'],int(r['model_ms'])
            ref=refs[j]+'_'+h
            need(src[ref]['sha']==rules[ref]['sha'] and len(src[ref]['loop'])==2)
            offset=9 if h=='120' else 5
            minutes=','.join(map(str,range(offset,60,15)))
            need(cron[ref]['lines']==["    - cron: '"+minutes+" * * * *'"])
            old=prev.pop(j)
            s,tag,body=old['line'].split(' ',2)
            z=json.loads(body)
            need(tag=='ALGO_'+h+'_PAPER' and z['tail']==old['tail'] and z['live'] is False)
            need(z['observed_until']==z['next']==old['until']==t and t%900000==0)
            need(bool(z['position'])==(r['side']=='exit'))
            before=ts(s)
            first,cmd,result=map(ts,jobs.pop(j))
            event=trig.pop(j)
            a=event['trigger_ms']
            need(event['event']=='schedule' and t<=before<a<=first<=cmd<=result and result-t==int(r['total_ms']))
            slot=t+900000+offset*60000
            out.append(dict(h=h,n=r['n'],side=r['side'],model_ms=t,job=j,run=event['run'],previous_run=old['run_id'],
                prior_log_lag=before-t,prior_to_result=result-before,slot_delta=a-slot,
                trigger_to_first=first-a,first_to_result=result-first,model_to_result=result-t,
                signal_received_ms=None))
    need(len(out)==22 and not prev and not jobs and not trig and len(set(x['run'] for x in out))==22)
    return out
if __name__=='__main__':
    rows=run()
    if '--csv' in sys.argv:
        w=csv.DictWriter(sys.stdout,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    else:
        metrics={}
        for h in ('120','240','all'):
            for side in ('entry','exit','all'):
                group=[x for x in rows if h in (x['h'],'all') and side in (x['side'],'all')]
                metrics[h+'_'+side]={}
                for k in list(rows[0])[7:-1]:
                    v=[x[k] for x in group]
                    metrics[h+'_'+side][k]=[len(v),min(v),median(v),max(v)]
        print(json.dumps(metrics,indent=2))
