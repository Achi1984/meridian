"""Reconcile scheduled starts and prior checkpoints. All intervals in ms."""
from pathlib import Path
from statistics import median
from datetime import datetime
import csv,json
root=Path(__file__).resolve().parents[1]
def read(name):return json.loads((root/(name+'.json')).read_bytes())
def timestamp(t):
    assert t.startswith('2026-12-') and t.endswith('Z')
    return int(datetime.fromisoformat(t[:19]+'+00:00').timestamp())*1000+int(t[20:23])
a,b,c=[read(file) for file in ('raw185/triggers','raw185/prev','raw180/job')]
assert len(a)==22 and a.keys()==b.keys()==c.keys() and len(set(v['run'] for v in a.values()))==22
rows={x['job']:x for x in csv.DictReader((root/'ALGO180.csv').open())}
summary={}
for group in ('entries','otherlogs','logs'):
    for x in read('raw165/'+group):
        t,tag,data=x['line'].split(' ',2)
        if tag not in ('ALGO_120_PAPER','ALGO_240_PAPER'):continue
        j=str(x['job'])
        old=b[j]
        u,name,body=old['line'].split(' ',2)
        observed,prior=json.loads(data),json.loads(body)
        h=tag[5:8]
        assert name==tag and all(not v['live'] and v['market']=='ALGO-USDT-SWAP' and v['minutes']==int(h) for v in (observed,prior))
        r=rows.pop(j)
        side='entry' if observed['position'] else 'exit'
        assert (r['side'],r['minutes'])==(side,h)
        assert bool(prior['position'])!=bool(observed['position'])
        model=prior['next']
        assert old['tail']==prior['tail'] and old['until']==prior['observed_until']==model==int(r['model_ms'])==observed['observed_until']-900000
        assert model==(observed['position']['at'] if side=='entry' else prior['position']['at']+int(h)*60000)
        first,cmd,result=map(timestamp,c[j])
        prev=timestamp(u)
        trigger=a[j]['trigger_ms']
        assert a[j]['event']=='schedule' and str(x.get('run_id',a[j]['run']))==a[j]['run']
        assert model+90000<=prev<trigger<=first<cmd<result==timestamp(t)
        assert result-model==int(r['total_ms'])
        for key in ('all',h,h+'_'+side):
            for field,value in dict(prev_vs_model=prev-model,gap=result-prev,trigger_first=first-trigger,trigger_log=result-trigger,trigger_vs_model=trigger-model).items():
                summary.setdefault(key,{}).setdefault(field,[]).append(value)
assert not rows
print(json.dumps({k:{f:[len(v),min(v),median(v),max(v)] for f,v in m.items()} for k,m in summary.items()},indent=2))
