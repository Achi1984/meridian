"""One isolated observation. Never request a fresh quote for an old execution."""
import json, math, time
M=60000
Q=15*M
LOCK=1798758000000
NAMES=('Control','OI','Adaptive')
def clock():return time.time_ns()//1000000
def guard(now):
    if max(clock(),now)>=LOCK:raise ValueError('year lock')

def capture(row,t,now):
    guard(now)
    if t%Q or not t+7*M<=now<t+Q:raise ValueError('slot')
    s=json.loads(row['ledger'].split('```json\n')[1].split('\n```')[0])
    if s['schema']!='ALGO-199.1' or set(s['accounts'])!=set(NAMES):raise ValueError('schema')
    last=s['last']
    if last>now or last>=LOCK:raise ValueError('future')
    if s['paused'] or row['active'] not in (True,'true','t'):return 'paused',dict(last=last)
    if last<t:return 'no_current_snapshot',dict(last=last)
    m=s['market']
    if m['t']!=t or not 0<=last-m['quote_ms']<=10000 or not 0<m['bid']<m['ask']<math.inf:
        return 'invalid_market',dict(last=last)
    events=[e for e in s['signals'] if e['t']==t]
    if len(events)>1:raise ValueError('duplicate')
    outcomes={n:events[0][n] for n in NAMES} if events else {}
    status=('data_gap' if m['errors'] else 'unresolved_signal' if m['signal'] and not events
            else 'late' if last>=t+6*M else 'ok')
    accounts={}
    for n in NAMES:
        a=s['accounts'][n]
        p=a['position']
        closed=[x for x in a['trades'] if t<=x['exit']<=last]
        if len(closed)>1:raise ValueError('duplicate exit')
        accounts[n]=dict(cash=a['cash'],position=p,exit=closed[0] if closed else None)
    return status,dict(last=last,quote=m['quote_ms'],bid=m['bid'],ask=m['ask'],
                       errors=m['errors'],outcomes=outcomes,accounts=accounts)
