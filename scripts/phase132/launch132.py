"""One independent ledger per variant, no live trading or API credentials."""
from pathlib import Path
import json,sys
from bar120 import dt
from engine132 import advance,validate,DAY
from feed132 import OKX,collect

def observe(s,now,read=collect):
    validate(s)
    t=(now-120000)//DAY*DAY
    if t<s['observed_until']: raise ValueError('clock regression')
    events=[]
    if t<s['start']:
        _,_,signals,phase,detail=read(t,set())
        return dict(s,heartbeat=now,preview=detail),events
    day=s['observed_until']+DAY if s['observed_until'] else s['start']
    if (t-day)//DAY>30: raise ValueError('manual reconciliation needed')
    while day<=t:
        o,r,signals,phase,detail=read(day,set(s['positions']))
        if detail['cutoff']!=day-DAY or detail['phase']!=phase: raise ValueError('invalid phase')
        late=now-day>3*3600000
        updated,ev=advance(s,day,o,r,[] if late else signals,phase)
        updated.pop('preview',None)
        updated.update(heartbeat=now,observation=detail,missed=s.get('missed',0)+int(late))
        events.append(dict(action='decision',day=day,phase=phase,opens=o,rates=r,signals=signals,
                           late=late,detail=detail))
        events.extend(ev)
        s=updated
        day+=DAY
    return s,events

def board(s):
    title='Long/Short-Wechsel' if s['variant']=='switch' else 'Long im Bullenmarkt'
    info=s.get('observation',s.get('preview',{}))
    last=dt(s['observed_until']).date() if s['observed_until'] else 'noch keine Abrechnung'
    return f"""# {s['version']} · {title} · Paper

{dt(s['heartbeat']):%d.%m.%Y %H:%M} UTC · {s['status']} · erster Termin {dt(s['start']):%d.%m.%Y} um 00 Uhr UTC

| Start | Equity | Netto | Doppelte Handelskosten | Max. Rückgang |
|---:|---:|---:|---:|---:|
| 1.000 USDT | {s['equity']:.2f} | {s['net']:+.2f} | {s['equity_stress']-1000:+.2f} | {s['max_dd']:.2f} % |

Kosten gebucht {s['cost']:.2f} USDT · Funding gezahlt {s['funding']:+.2f} USDT · Netto inklusive Ausstiegsreserve

Offen {len(s['positions'])} · abgeschlossen {s['closed']} · Pausen {s['pauses']} · verpasste Einstiegsfenster {s.get('missed',0)}

Letzter Kontotag {last} · Signalphase {info.get('phase')} aus Tagesdaten bis {info.get('asof')} · {info.get('count')} Altcoins

OKX-Simulation am UTC-Tagesanfang. Signale einen Tag verzögert. 5 % je Position bis 50 USDT, maximal drei Positionen. 14 Tage Haltedauer, früherer Ausstieg bei 3 % Tagesverlust oder 15 % Rückgang vom Hoch. Prüfung einmal täglich.

[Kontodaten](state.json) · [Barometer](https://github.com/Achi1984/meridian/blob/v12-market126/Dashboard.md) · [Vergleich](https://github.com/Achi1984/meridian/blob/v12-report126/sizing.csv)
"""

if __name__=='__main__':
    s=json.loads(Path('ledger/state.json').read_text())
    if sys.argv[1]!=s['variant']: raise ValueError('wrong account')
    updated,events=observe(s,OKX().now())
    out=Path('result')
    out.mkdir()
    for k,v in [('state',updated),('events',events)]:
        (out/(k+'.json')).write_text(json.dumps(v,sort_keys=True,allow_nan=False)+'\n')
    (out/'Dashboard.md').write_text(board(updated))
