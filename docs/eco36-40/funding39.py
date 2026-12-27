"""ECO39, offline only. USDT paid positive, credits negative.
Funding rates (trimmed to relevant window, actual realizedRate)
https://www.okx.com/api/v5/public/funding-rate-history?instId={ALGO|WLD}-USDT-SWAP&limit=100&after=1798399800000
Confirmed 1m open as price reference at settlement, URLs in marks.json.
An interval is (entry,exit]. Model and command timestamps are distinct.
Price-time sensitivities are not broker charges or a new backtest.
"""
import json, hashlib
from pathlib import Path
from decimal import Decimal as D
from datetime import datetime
BASE=Path(__file__).resolve().parents[1]
def check(cond):
    if not cond: raise ValueError('inconsistent funding evidence')
def read(path,pin,raw=False,strip=False):
    data=path.read_bytes()
    if strip:data=data.rstrip()
    check(hashlib.sha256(data).hexdigest()==pin)
    return data.decode() if raw else json.loads(data,parse_float=D)
def stamp(s):
    t=datetime.fromisoformat(s)
    return int(t.timestamp())*1000+t.microsecond//1000
def run(base=BASE):
    src=base/'fund40'
    rates={}
    for s,p in [('ALGO','24132855e3cd4ab78160c42b0fd678577a8927dc47fdd0d9d831dfa9a9eb5929'),('WLD','39042c618bc9f074623ff5dc61d6428cc2e28fc6c033e50f418cb9ace300e6c9')]:
        rates[s]={}
        for row in read(src/(s+'-rates.json'),p):
            t=int(row['fundingTime'])
            check(row['instId']==s+'-USDT-SWAP' and t not in rates[s] and 1796083200000<=t<1798758000000)
            rates[s][t]=D(row['realizedRate'])
        a=sorted(rates[s])
        check(a==list(range(a[0],a[-1]+1,28800000)))
    px={}
    for e in read(src/'marks.json','adb27126f29eb4ca6bdbf862cacce4d9700f31a4c5ecf715d5003f9338859a34'):
        r=e['row']
        check(r[-1]=='1' and int(r[0])==e['t'] and D(r[1])>0)
        px[e['symbol'],e['kind'],e['t']]=D(r[1])
    log=read(base/'src/times.tsv','957532c818e82b0a893ee421470c2c3472a77ba0c03c772e7217ceb1bb5f1d43',True)
    clocks={r[0]:stamp(r[2]) for r in map(str.split,log.splitlines())}
    manifest=read(base/'src/events.tsv','ff65c40a169ba028a589d703837f12e61cfdd9adcd80511be2f186ae9a060d74',True)
    trades={'ALGO240':[],'ALGO480':[],'WLD':[]}
    pairs={}
    for b,_,file,pin in map(str.split,manifest.splitlines()):
        if b not in ('v12-algo-240','v12-algo-480'):continue
        for e in read(base/'input'/b/'events'/file,pin,strip=True):
            if e['action']=='comparison':continue
            pairs.setdefault((b,e['at']),{})[e['action']]=(e,clocks[file.split('-')[0]])
    for (b,start),pair in sorted(pairs.items()):
        r,c=pair['entry']
        x,d=pair['exit']
        trades['ALGO'+b[-3:]].append((start,x['exit_time'],c,d,r['qty'],x['funding']))
    w=read(base/'input/wld.json','ae9f62e5448d3a51b3284f0caafb8680131c052eaae8bcfd61b241240dab1a0e')
    for r in w['accounts']['baseline']['ledger']:
        trades['WLD'].append((r['entry_ms'],r['exit_bar_ms'],r['signal_observed_ms'],r['exit_receipt_ms'],r['side']*D(100)/r['entry_fill'],r['funding_paid']))
    result={}
    for book,positions in trades.items():
        s='ALGO' if book.startswith('ALGO') else 'WLD'
        rows=[]
        for i,(a,b,c,d,q,f) in enumerate(positions,1):
            check(min(rates[s])<=a<=b and a<c<=d<=max(rates[s])+28800000)
            normal=sorted(t for t in rates[s] if a<t<=b)
            reference=sorted(t for t in rates[s] if c<t<=d)
            def cash(events,kind):
                return sum((q*rates[s][t]*px[s,kind,t] for t in events),D(0))
            rebuilt=cash(normal,'trade' if s=='ALGO' else 'mark')
            rows.append(dict(n=i,model_times=normal,reference_times=reference,journal=f,rebuilt=rebuilt,
                             mark_model=cash(normal,'mark'),mark_reference=cash(reference,'mark'),
                             mark_reference_lots=cash(reference,'mark')*(int(q/10)*10 if s=='ALGO' else int(q))/q,
                             matched=abs(rebuilt-f)<D('1e-10')))
        totals={k:sum(r[k] for r in rows) for k in ('journal','rebuilt','mark_model','mark_reference','mark_reference_lots')}
        result[book]=dict(rows=rows,totals=totals,matched=sum(r['matched'] for r in rows),actual_paid=None)
    return result
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))
