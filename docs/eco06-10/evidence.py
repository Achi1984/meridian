"""Fixed December paper records only. No fetching, backtest or activation."""
from pathlib import Path
from collections import defaultdict
from datetime import datetime,timezone
from decimal import Decimal as D

import csv,json,sys,hashlib
import crosscheck
from depth import check

def stamp(t):
    check(type(t) is int and 1796083200000<=t<1798758000000,'outside operational window')
    return datetime.fromtimestamp(t/1000,timezone.utc).isoformat(timespec='milliseconds')

def collect(root,src):
    proof=crosscheck.verify(root,src)
    def snapshot(file,pin,journal=False):
        data=file.read_bytes()
        if journal:data=data.rstrip()
        check(hashlib.sha256(data).hexdigest()==pin,'snapshot changed')
        return data
    def no_book(record):
        check(not set(record).intersection(('bid','ask','bids','asks','quotes','orderbook')),
              'new quote fields require separate verification')
    clock={}
    for line in snapshot(src/'times.tsv','957532c818e82b0a893ee421470c2c3472a77ba0c03c772e7217ceb1bb5f1d43').decode().splitlines():
        run,job,time,_=line.split()
        clock[run]=(int(datetime.fromisoformat(time).timestamp()*1000),job)
    pairs=defaultdict(dict)
    for line in snapshot(src/'events.tsv','ff65c40a169ba028a589d703837f12e61cfdd9adcd80511be2f186ae9a060d74').decode().splitlines():
        branch,_,file,pin=line.split()
        for e in json.loads(snapshot(root/branch/'events'/file,pin,True),parse_float=D):
            if e['action']=='comparison':continue
            no_book(e)
            run=file.split('-')[0]
            t,job=clock[run]
            pairs[branch,e['at']][e['action']]=(e,t,run,job)
    rows=[]
    for (branch,start),pair in sorted(pairs.items()):
        a,ts,run,job=pair['entry']
        b,te,erun,ejob=pair['exit']
        rows.append((branch,start,b['exit_time'],ts,te,a['qty']*a['entry'],1,'job',
                     run+'/'+job,erun+'/'+ejob))
    for w in json.loads(snapshot(root/'wld.json','ae9f62e5448d3a51b3284f0caafb8680131c052eaae8bcfd61b241240dab1a0e'))['accounts']['baseline']['ledger']:
        no_book(w)
        rows.append(('WLD',w['entry_ms'],w['exit_bar_ms']+1800000,w['signal_observed_ms'],
                     w['exit_receipt_ms'],D(100),w['side'],'signal','',''))
    events=defaultdict(list)
    records=[]
    for name,start,end,seen,exit_seen,amount,side,kind,inref,outref in rows:
        check(start<end and start<=seen<=exit_seen and amount>0,'clock or size')
        for t,direction in ((start,1),(end,-1)):
            events[t].append((direction,name,amount))
        records.append(dict(book=name,side=side,start_utc=stamp(start),end_exclusive_utc=stamp(end),
            proof=kind,seen_utc=stamp(seen),exit_evidence_utc=stamp(exit_seen),
            delay_ms=seen-start,exit_delay_ms=exit_seen-end,entry_run_job=inref,exit_run_job=outref,
            bid=None,ask=None,depth=None,executable_net=None,reason='NO_MATCHED_BOOK',
            state='LOCKED'))
    active={}
    peak=peak_all=D(0)
    maximum=joint=duration=0
    prev=min(events)
    for time in sorted(events):
        if len(active)-('WLD' in active)>=2:duration+=time-prev
        prev=time
        for direction,name,amount in sorted(events[time]):
            if direction<0:check(active.pop(name)==amount,'close')
            else:
                check(name not in active,'double booking')
                active[name]=amount
        maximum=max(maximum,len(active)-('WLD' in active))
        joint=max(joint,len(active))
        peak_all=max(peak_all,sum(active.values()))
        peak=max(peak,sum(v for k,v in active.items() if k!='WLD'))
    check(not active,'incomplete')
    checks=dict(count=len(rows),max_algo=maximum,peak_usdt=float(peak),max_joint=joint,
                unique_algo=len({r[1] for r in rows if r[0]!='WLD'}),
                same_bar_wld=sum(n=='WLD' and e-s==1800000 for n,s,e,*_ in rows),
                late_wld=sum(n=='WLD' and t>s for n,s,e,t,*_ in rows),
                wld_elapsed=sum(n=='WLD' and t>=e for n,s,e,t,*_ in rows))
    check(checks==proof,'second calculation failed')
    checks.update(peak_all=float(peak_all),overlap_minutes=duration/60000,
                  state='LOCKED',matched_books=sum(x['depth'] is not None for x in records),executable_net=None)
    return records,checks

if __name__=='__main__':
    rows,summary=collect(Path(sys.argv[1]),Path(sys.argv[2]))
    out=csv.DictWriter(sys.stdout,fieldnames=rows[0])
    out.writeheader()
    out.writerows(rows)
    print(json.dumps(summary),file=sys.stderr)
