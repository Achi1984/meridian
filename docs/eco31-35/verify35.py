"""ECO35. Independent reconstruction of the requested operational times.

No prices, strategy evaluation or network calls. Rebuild records first and
compare with ECO30 only after reconstruction. Equal timestamps do not prove
order sequence or independent liquidity. UTC calendar dates refer to the
reference times only, not necessarily to the archive's file boundaries.
"""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
import json

BASE = Path(__file__).resolve().parents[1]
A, W = 'ALGO-USDT-SWAP', 'WLD-USDT-SWAP'
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)

def check(ok):
    if not ok:
        raise ValueError('inconsistent reference evidence')

def read(path, digest, strip=False):
    data = path.read_bytes()
    if strip:
        data = data.rstrip()
    check(sha256(data).hexdigest() == digest)
    return data.decode()

def stamp(value):
    t = EPOCH + timedelta(milliseconds=value) if type(value) is int else datetime.fromisoformat(value)
    check(t.utcoffset() == timedelta(0) and (t.year, t.month) == (2026, 12))
    return t.isoformat(timespec='milliseconds')

def rebuild(base=BASE):
    manifest = read(base/'src/events.tsv','ff65c40a169ba028a589d703837f12e61cfdd9adcd80511be2f186ae9a060d74')
    times = read(base/'src/times.tsv','957532c818e82b0a893ee421470c2c3472a77ba0c03c772e7217ceb1bb5f1d43')
    log = json.loads(read(base/'proof/logs.json','58c399e4b439e6a906b61c1ecc2b3bfb7f013283bc82d5f0356140fc698edaf4'))
    journal = json.loads(read(base/'input/wld.json','ae9f62e5448d3a51b3284f0caafb8680131c052eaae8bcfd61b241240dab1a0e'))
    clocks = {run:(job,ts) for run,job,ts,script in map(str.split,times.splitlines())
              if script=='scripts/reversal240/paper.py'}
    check(len(log)==len(clocks)==8)
    for run,job,first,cmd,_ in log:
        check(clocks[str(run)]==(str(job),cmd) and stamp(first)<=stamp(cmd))
    jobs = defaultdict(dict)
    for branch,_,file,digest in map(str.split,manifest.splitlines()):
        if branch!='v12-algo-240':
            continue
        _,cmd = clocks.pop(file.split('-')[0])
        events = json.loads(read(base/'input'/branch/'events'/file,digest,True))
        row, = [e for e in events if e['action']!='comparison']
        pair = jobs[row['at']]
        check(row['action'] in ('entry','exit') and row['action'] not in pair)
        pair[row['action']] = (row,cmd)
    check(not clocks and len(jobs)==4)
    rows=[]
    def add(symbol, number, start, leg, ts, kind):
        when=stamp(ts)
        rows.append(dict(instrument=symbol,number=number,leg=leg,model_start=stamp(start),
                         reference_utc=when,utc_date=when[:10],reference=kind,
                         order_arrival=None,archive_coverage='UNVERIFIED',executable_price=None))
    for n,(start,pair) in enumerate(sorted(jobs.items()),1):
        a,b = pair['entry'],pair['exit']
        check(b[0]['exit_time']==start+14400000 and a[0]['qty']==b[0]['qty'])
        check(stamp(start)<stamp(a[1])<stamp(b[0]['exit_time'])<stamp(b[1]))
        add(A,n,start,'entry',a[1],'command')
        add(A,n,start,'exit',b[1],'command')
    check(journal['instrument']==W and journal['orders_placed'] is False)
    wld=journal['accounts']['baseline']['ledger']
    check(len(wld)==18)
    flags={'same_bar':[], 'signal_after_entry_bar':[]}
    for n,event in enumerate(wld,1):
        start,signal,received,end,closed=(event[k] for k in
            ('entry_ms','signal_observed_ms','entry_receipt_ms','exit_bar_ms','exit_receipt_ms'))
        check(event['signal_ms']==start and start<signal<=received<=closed)
        check(start<=end and received>=start+1800000 and closed>=end+1800000)
        if start==end:
            flags['same_bar'].append(n)
        if signal>=start+1800000:
            flags['signal_after_entry_bar'].append(n)
        add(W,n,start,'entry',signal,'signal')
        add(W,n,start,'exit',closed,'bar_receipt')
    return rows,flags

def run(base=BASE):
    base=Path(base)
    rows,flags=rebuild(base)
    check(rows==json.loads((base/'targets30.json').read_text()))
    refs=defaultdict(list)
    for row in rows:
        refs[row['instrument'],row['reference_utc']].append((row['number'],row['leg']))
    books={}
    for symbol in (A,W):
        dates=sorted({t[:10] for s,t in refs if s==symbol})
        books[symbol]=dict(dates=dates,legs=sum(len(v) for (s,_),v in refs.items() if s==symbol),
            unique_times=sum(s==symbol for s,t in refs),
            coincident={t:v for (s,t),v in refs.items() if s==symbol and len(v)>1})
    return dict(books=books,legs=len(rows),instrument_times=len(refs),
                unique_utc_times=len({t for s,t in refs}),
                instrument_days=sum(len(x['dates']) for x in books.values()),
                utc_days=len({t[:10] for s,t in refs}),wld_flags=flags,state='BLOCKED')

if __name__=='__main__':
    print(json.dumps(run(),indent=2))
