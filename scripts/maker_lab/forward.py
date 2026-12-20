"""M-LS18. Frozen prospective comparison. Publish only verified whole UTC days."""
import hashlib
import json
from pathlib import Path
import sys
import time

from lab import COST, history, encode
from sample import collect
from sweep import BAR
from study import START, DAY, HERE, compare, development, signals

def fingerprint():
    files=[HERE/f for f in ('study.py','sample.py','forward.py')]
    files.extend(HERE.parent/'v12'/f for f in ('desk.py','l2_archive.py','maker.py',
                 'sweep.py','challengers.py','attribution.py','risk.py'))
    return hashlib.sha256(encode(COST).encode()+b'\0'.join(f.read_bytes() for f in files)).hexdigest()


def advance(state,now):
    rev=fingerprint()
    if state is None:
        state=dict(start=START,end=START,revision=rev,bars=[],funding={},rows=[],accounts={})
    if state['revision']!=rev or state['start']!=START:
        raise ValueError('forward cohort changed')
    day=state['end']
    # Give the UTC+8 tape and the UTC book at least a full extra day.
    if day+2*DAY>now:
        return state
    bars,rates=history(day-DAY if day==START else day,day+DAY)
    bars=state['bars']+bars
    rates={**{int(k):v for k,v in state['funding'].items()},**rates}
    if bars[0]['time']!=START-DAY or bars[-1]['time']+BAR!=day+DAY:
        raise ValueError('wrong day')
    volumes={b['time']:b['volume'] for b in bars}
    items=[dict(at=t,side=s,limit=p,volume=volumes[t]) for t,(s,p,_) in signals(bars,START).items() if t>=day]
    fresh=collect(day,items) if items else dict(results=[],status='ok')
    if fresh['status']!='ok':
        raise ValueError('archive not complete, retain prior state')
    rows=state['rows']+fresh['results']
    accounts=compare(bars,rates,START,rows,'forward')
    for k,old in state['accounts'].items():
        for field in ('trades','decisions'):
            if accounts[k][field][:len(old[field])]!=old[field]:
                raise ValueError('history revised')
    return dict(state,end=day+DAY,bars=bars,funding=rates,rows=rows,accounts=accounts)


def publish(history_path,out):
    if any(p.exists() for p in (HERE/'STOP',HERE.parent/'v12/STOP',out/'STOP')):
        raise SystemExit('STOP')
    out.mkdir(exist_ok=True)
    file=out/'forward.json'
    dev=development(history_path)
    now=int(time.time()*1000)
    state=advance(json.loads(file.read_text()) if file.exists() else None,now)
    report=dict(as_of=now,forward_start=START,forward_end_exclusive=state['end'],
                status='pending' if state['end']==START else 'observing')
    for name,results in [('development',dev),('forward',state['accounts'])]:
        report[name]=[x['summary'] for x in results.values()]
        for x in report[name]:
            print(name,x['variant'],x['trades'],round(x['net'],4))
    lines=['# Meridian V12 · Maker-Test', '',
           'Je 1.000 USDT. Modellierte Vollausführungen. Keine Live-Orders.', '',
           'Vorwärtstest ab 21.12.2026 UTC. Daten bis ausschließlich '+
           time.strftime('%d.%m.%Y',time.gmtime(state['end']/1000))+' UTC.']
    for label,key in [('Vorwärtstest','forward'),('Entwicklung · 21.10.–01.12.2026 UTC','development')]:
        lines.extend(['','## '+label,''])
        if not report[key]:
            lines.append('Noch kein vollständiger Archivtag ausgewertet.')
            continue
        lines.extend(['| Variante | Trades | Offen | Netto USDT | Ohne besten Trade | Drawdown |',
                      '|---|---:|---:|---:|---:|---:|'])
        for r in report[key]:
            lines.append('| {variant} | {trades} | {open} | {net:+.2f} | {ex_best:+.2f} | {drawdown:.2%} |'.format(**r))
    (out/'README.md').write_text(chr(10).join(lines)+chr(10))
    file.write_text(encode(state))
    (out/'development.json').write_text(encode(dev))
    (out/'report.json').write_text(encode(report))

if __name__=='__main__':
    publish(sys.argv[1],Path(sys.argv[2]))
