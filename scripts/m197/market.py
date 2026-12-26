"""M19.61–63. Signal-relative market conditions as of minute 240."""
from pathlib import Path
from statistics import median
import hashlib, json, sys

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(SCRIPTS/'m195'/'relative'))
sys.path.insert(0,str(SCRIPTS/'m196'))
from sources import read_closes, get_times, guard, PEERS, CONTROLS, STEP, END
from flow import flows, audit_zero, MIN, START

PIN = '385fbb9c7d286a58dca848325efe742a32d12856cc42f1f8d7493f3d0ab83fb9'
SYMBOLS = ('ALGO',*CONTROLS)


def endpoints(t):
    guard(t,t+240*MIN)
    if t % STEP or t-STEP < START or t+240*MIN > END:
        raise ValueError('signal outside historical grid')
    return t-STEP, t+15*STEP


def factors(panel,t,flow):
    a,b=endpoints(t)
    ret={s:panel[s][b]/panel[s][a]-1 for s in SYMBOLS}
    f=flow[t+210*MIN,30]
    return dict(btc=ret['BTC'],eth=ret['ETH'],algo=ret['ALGO'],
                median=median(ret[s] for s in PEERS),
                breadth=sum(ret[s]>0 for s in PEERS),
                perp=f['perp'],spot=f['spot'])


def market(times,prior=Path('/tmp/m194'),relative=Path('/tmp/m195relative')):
    guard()
    times=list(times)
    if len(set(times))!=123 or len(times)!=123:
        raise ValueError('expected 123 distinct historical signals')
    needed={x for t in times for x in endpoints(t)}
    checks={}
    panel={s:read_closes(prior if s=='ALGO' else relative,s,needed,checks) for s in SYMBOLS}
    digest=hashlib.sha256(json.dumps(checks,sort_keys=True).encode()).hexdigest()
    if digest!=PIN:
        raise ValueError(('archive mismatch',digest))
    starts=[t+210*MIN for t in times]
    flow=flows(prior,starts)
    for s in ('perp','spot'):
        audit_zero(prior,starts,s)
    return {t:factors(panel,t,flow) for t in times}


if __name__=='__main__':
    times=get_times(Path('/tmp/m194'))
    values=list(market(times).values())
    for name,predicate in [('BTC and ETH',lambda x:x['btc']>0 and x['eth']>0),
                           ('breadth',lambda x:x['breadth']>=3),
                           ('strong',lambda x:x['algo']>x['median']),
                           ('perp',lambda x:x['perp']>.5),
                           ('spot',lambda x:x['spot']>.5)]:
        print(name,sum(map(predicate,values)),len(values))
