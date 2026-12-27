"""ECO52. Prior ledger checkpoints and original job output. No trading code executed.
Additional rates from https://www.okx.com/api/v5/public/funding-rate-history?instId=ALGO-USDT-SWAP&limit=3&after=1797926400000
The print timestamp bounds availability, not first publication or receipt.
"""
import json
from hashlib import sha256
from pathlib import Path
from statistics import median
from datetime import datetime
ROOT=Path(__file__).resolve().parents[1]
STEP=900000

def check(ok):
    if not ok: raise ValueError('inconsistent checkpoint evidence')

def load(name,pin):
    b=(ROOT/name).read_bytes()
    check(sha256(b).hexdigest()==pin)
    return json.loads(b)

def ms(line):
    dt=datetime.fromisoformat(line.split()[0])
    return int(dt.timestamp())*1000+dt.microsecond//1000

def verify(state,bars,rates):
    t=state['next']
    check(state['position'] is None and state['cash']>0 and state['observed_until']==t)
    check(state['live'] is False and state['mode']=='paper' and state['market']=='ALGO-USDT-SWAP')
    seq=[bars[i] for i in range(t-97*STEP,t,STEP)]
    sub={x['time']:rates[x['time']] for x in seq if x['time']%(32*STEP)==0}
    encoded=json.dumps([seq,sub],sort_keys=True,allow_nan=False).encode()
    check(state['tail']==sha256(encoded).hexdigest())
    b=seq[-1]
    check(b['close']==state['mark'] and b['high']>=1.02*seq[-4]['open']
          and b['close']<b['open'] and b['close']<=.995*b['high']
          and b['volume']>=1.5*median(i['volume'] for i in seq[:-1]))

def run():
    prev=load('proof/prev52.json','2b50aed0424c933065c5f67ebe506eb431fccba92ec85a07c309392eaf4556a0')
    rates=load('fund40/ALGO-rates.json','24132855e3cd4ab78160c42b0fd678577a8927dc47fdd0d9d831dfa9a9eb5929')
    rates+=load('proof/extra52.json','523ded572c3c7d4888daf37e003b94658fddf9b0ee43a64485a9ba90487762b2')['data']
    check(all(x['instId']=='ALGO-USDT-SWAP' for x in rates))
    rates={int(x['fundingTime']):float(x['realizedRate']) for x in rates}
    events=load('events40.json','422b338045345de9056de8302ecfb3211634f6321313b851a749eba6ec273640')['algo']
    jobs=load('proof/logs.json','58c399e4b439e6a906b61c1ecc2b3bfb7f013283bc82d5f0356140fc698edaf4')
    check(sha256((ROOT/'proof/algo.txt').read_bytes()).hexdigest()=='855faa96b484e302e8797c2dfcb95359fc05140b1bada57e62bd40a84a1fbf20')
    bars={}
    for path in sorted((ROOT/'tape40').glob('bars*.json')):
        for row in json.loads(path.read_bytes())['data']:
            t=int(row[0])
            rec=dict(time=t,**dict(zip('open high low close volume'.split(),map(float,row[1:6]))))
            check(row[-1]=='1' and bars.setdefault(t,rec)==rec)
    rows=[]
    for r in prev:
        run_id,job,_,cmd,rev=next(j for j in jobs if j[0]==r['run'])
        check(job==r['job'] and r['source'][0].split()[1]==rev and r['source'][-1].split()[1]==r['ref'])
        check(r['message']==f"ALGO 240m paper checkpoint {r['prev']}" and r['js'][0][1]=='simulate')
        state=json.loads(r['state'])
        check(state==json.loads(r['prev_print'].split(' ALGO_240_PAPER ')[1]))
        verify(state,bars,rates)
        t=state['next']
        entry=json.loads(r['printed'].split(' ALGO_240_PAPER ')[1])
        check(entry['position']['at']==t and entry['observed_until']==t+STEP)
        e=next(x for x in events if x['at']==t and x['leg']=='entry')
        end=ms(r['prev_print'])
        check(t+90000<=ms(r['cmd'])<=end<t+STEP<ms(cmd)==e['cmd']<=ms(r['printed'])==e['result'])
        rows.append(dict(n=e['n'],run=run_id,prior_run=r['prev'],prior_job=r['js'][0][0],
            ledger=r['ref'],at=t,prior_command=ms(r['cmd']),inputs_by=end,prior_tail=state['tail'],
            inputs_by_lag_ms=end-t,remaining_ms=ms(cmd)-end,entry_print=e['result'],
            receipt=None,decision=None,fill=None))
    check(len(rows)==4 and {r['n'] for r in rows}=={1,2,3,4})
    return dict(rows=rows,median_inputs_by_ms=median(r['inputs_by_lag_ms'] for r in rows),
                median_remaining_ms=median(r['remaining_ms'] for r in rows),state='BLOCKED')

if __name__=='__main__':print(json.dumps(run(),indent=2))
