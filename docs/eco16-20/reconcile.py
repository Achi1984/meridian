"""ECO16–18 and 20. Frozen operational evidence only, no strategy execution."""
import json,sys,hashlib,math,statistics
from pathlib import Path
from datetime import datetime
import check20
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'last'))
import review
PINS={'logs.json':'58c399e4b439e6a906b61c1ecc2b3bfb7f013283bc82d5f0356140fc698edaf4',
      'quotes.json':'4ab993e83a482c8ea73fbef384c7469f2049743aae110ebe20a4976c79ee50ed',
      'algo.txt':'855faa96b484e302e8797c2dfcb95359fc05140b1bada57e62bd40a84a1fbf20',
      'wld.txt':'f7d4c1d2c6b4a929cd0c6e676ca93b7239558a055d021c931453f43ae234fe3d'}

def read(name):
    data=(ROOT/'proof'/name).read_bytes()
    if hashlib.sha256(data).hexdigest()!=PINS[name]:
        raise ValueError('changed evidence')
    return json.loads(data) if name.endswith('.json') else data.decode()

def ms(s):
    t=datetime.fromisoformat(s)
    if t.utcoffset() is None or t.utcoffset().total_seconds() or not (t.year==2026 and t.month==12):
        raise ValueError('outside diagnostic window')
    return int(t.timestamp())*1000+t.microsecond//1000

def costs(capital,hosting,ai,data,hours,hourly):
    if capital<=0 or not all(math.isfinite(x) and x>=0 for x in (capital,hosting,ai,data,hours,hourly)):
        raise ValueError('invalid scenario')
    annual=12*(hosting+ai+data+hours*hourly)
    return dict(annual=annual,required_pct=annual*100/capital)

def timing(start,first,command):
    if not start<=first<=command or command-start<990000:
        raise ValueError('timeline')
    return dict(bar_ms=900000,buffer_ms=90000,residual_ms=command-start-990000,
                first_log_to_command_ms=command-first)

def run():
    base=review.run()
    independent=check20.verify()
    read('algo.txt')
    read('wld.txt')
    logs={f'{r}/{j}':(ms(first),ms(cmd),rev) for r,j,first,cmd,rev in read('logs.json')}
    quotes=read('quotes.json')
    out={}
    for b,y in independent.items():
        x=base['books'][b]
        rows=[r for r in base['records'] if r['book']==b]
        algo=b=='v12-algo-240'
        bar=900000 if algo else 1800000
        review.check(len(rows)==y['n'] and sum(r['delay_ms']>bar for r in rows)==y['after_close'])
        review.check(abs(x['stress']-float(y['stress']))<1e-7)
        review.check(abs(x['model']-float(y['net']))<1e-7)
        for k,z in y['exits'].items():
            lags=[r['exit_delay_ms']-(bar if algo else 0) for r in rows if r.get('reason_exit','fixed240')==k]
            review.check(len(lags)==z['n'] and statistics.median(lags)==z['median_after_close_ms'])
        for r in rows:
            if algo:
                for leg,field,log in [('entry','start_utc','seen_utc'),('exit','end_exclusive_utc','exit_evidence_utc')]:
                    first,cmd,rev=logs.pop(r[leg+'_run_job'])
                    start=ms(r[field])
                    review.check(cmd==ms(r[log]))
                    r[leg]=dict(timing(start,first,cmd),revision=rev,
                        quote_offsets_ms=[(q['quote_ms']-start,q['quote_ms']-cmd) for q in quotes])
            else:
                review.check(ms(r['bar_received'])>=ms(r['start_utc'])+bar)
        out[b]=dict(model=x['model'],stress=x['stress'],monthly_once=x['stress']/12,
                    rows=rows,exits=y['exits'],executable_net=None,state='BLOCKED')
    review.check(not logs and len(out)==2)
    return dict(books=out,scenarios={str(c):[costs(c,h,0,0,t,20) for h,t in [(0,0),(5,0),(5,1)]]
                                    for c in (1000,10000,50000)},state='LOCKED')

if __name__=='__main__':
    print(json.dumps(run(),indent=2,allow_nan=False))
