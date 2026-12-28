"""Cross-check raw180 job clock triples vs ECO165 raw logs. Milliseconds."""
import json, statistics
from pathlib import Path
from datetime import datetime
root=Path(__file__).resolve().parents[1]
def read(p):return json.loads((root/p).read_bytes())
def ms(ts):
    assert ts.startswith('2026-12-')
    dt=datetime.fromisoformat(ts)
    return int(dt.timestamp())*1000+dt.microsecond//1000
jobs=read('raw180/job.json')
data={}
for f in ['entries','otherlogs','logs']:
    for e in read('raw165/'+f+'.json'):
        time,tag,payload=e['line'].split(' ',2)
        if tag not in ('ALGO_120_PAPER','ALGO_240_PAPER'):continue
        row=json.loads(payload)
        first,cmd,result=jobs.pop(str(e['job']))
        assert time==result and e.get('cmd',cmd)==cmd
        obs=row['observed_until']
        assert obs<ms(first)<ms(cmd)<ms(time)
        for group in [tag[5:8],tag[5:8]+('_in' if row['position'] else '_out')]:
            for name,dt in [('obs_first',ms(first)-obs),('first_cmd',ms(cmd)-ms(first)),('cmd_log',ms(time)-ms(cmd)),('first_log',ms(time)-ms(first))]:
                data.setdefault(group+'_'+name,[]).append(dt)
assert not jobs
print(json.dumps({k:[len(v),min(v),statistics.median(v),max(v)] for k,v in data.items()},indent=2))
