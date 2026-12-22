"""Two independent OKX paper ledgers. Public observations only."""
from pathlib import Path
from datetime import date
import json,sys
from urllib.request import urlopen,Request
import cap114,bar120
from engine120 import advance,BAR,HOLD
from feed108 import OKX
from bar120 import month,dt,DAY

def sentiment(end):
    req=Request('https://api.alternative.me/fng/?limit=3&format=json',
                headers={'User-Agent':'Meridian-Research/1.0'})
    with urlopen(req,timeout=6) as response:
        rows=json.load(response)['data']
    for row in rows:
        t=int(row['timestamp'])*1000
        value=int(row['value'])
        if 0<=value<=100 and 0<=end-t<DAY:
            return dict(day=t,value=value)
    return {}


def snapshot(t):
    table=cap114.fetch(t)
    old=cap114.DATES
    try:
        cap114.DATES=[0,t]
        return cap114.select({str(t):table})[t]
    finally:
        cap114.DATES=old

def candidates(t,members):
    coins=[]
    for c,r in members.items():
        age=(dt(t).date()-date.fromisoformat(r[2])).days
        if age<0: raise ValueError('future listing')
        if age<365: coins.append(bar120.OKX.get(c,c))
    return sorted(coins)

def observe(s,f):
    end=(f.now()-30000)//BAR*BAR
    t=month(end)
    caps=dict(s.get('caps',{}))
    k=str(t)
    error=None
    if k not in caps:
        try:
            caps[k]=snapshot(t)
        except Exception as exc:
            error=type(exc).__name__
    caps={m:v for m,v in caps.items() if int(m)>=month(t-DAY)}
    names=candidates(t,caps[k]['members']) if k in caps else []
    live=f.instruments()
    required=set(s['positions'])|set(s['pending'])
    if required-live.keys(): raise ValueError('missing held contract')
    recovery=[]
    previous=s['observed_until']
    if required and end-previous>97*BAR:
        # No entry can survive beyond this point. Only replay actual exposure.
        until=previous+HOLD
        history={c:f.bars(c,until,97) for c in sorted(required)}
        s,recovery=advance(s,until,history,f,[])
        if s['positions'] or s['pending']:
            raise ValueError('incomplete recovery')
        s['missed']+=1
        recovery.append(dict(action='missed',windows=1,until=until,reason='recovery'))
        required=set()
    bars={}
    for c in sorted(required|({'BTC'}|set(names))&live.keys()):
        try: bars[c]=f.bars(c,end,97)
        except (ValueError,OSError):
            if c in required: raise
    eligible=sorted(set(names)&bars.keys())
    updated,events=advance(s,end,bars,f,eligible)
    b=s.get('barometer',{})
    if b.get('day')!=end//DAY*DAY or b.get('phase')=='unknown':
        try:
            b=bar120.current(f,caps)
            if b['day']>end: raise ValueError('cutoff')
        except Exception:
            b=dict(phase='unknown')
    mood=s.get('sentiment',{})
    if mood.get('day',0)<=end-DAY:
        try: mood=sentiment(end)
        except Exception: mood={}
    updated['sentiment']=mood
    for e in events:
        if e['action'] in ('post','blocked'):
            e.update(phase=b['phase'],bear_shadow=b['phase']=='bear')
    updated.update(caps=caps,cap_error=error,young=names,eligible=eligible,barometer=b)
    return updated,recovery+events

def board(s):
    b=s['barometer']
    t=dt(s['observed_until'])
    status='CMC fehlt, keine Einstiege' if s['cap_error'] else s['status']
    return f"""# {s['version']} · Young Short · {s['variant']} · Paper

{t:%Y-%m-%d %H:%M} UTC · {status} · 480 Minuten · keine Echtgeldaufträge

Start 1.000 USDT · Equity {s['equity']:.2f} · Netto {s['net']:+.2f} · maximaler Rückgang {s['max_dd']:.2f} %

Gebühren und Ausführungskosten {s['cost']:.2f} · Funding gezahlt {s['funding']:+.2f} · Netto bei doppelten Handelskosten {s['equity_stress']-1000:+.2f} USDT

Jung im Monatskorb {', '.join(s['young']) or '–'} · mit Kursdaten {', '.join(s['eligible']) or '–'}

Offen {len(s['positions'])} · wartend {len(s['pending'])} · geschlossen {s['closed']} · blockiert {s['blocked']} · verpasste Intervalle {s['missed']}

## Marktbarometer · {b['phase']}

Letzter UTC-Tag {b.get('asof')} · BTC {b.get('btc')}/100 · Altcoins {b.get('alts')}/100 · {b.get('count')} Märkte

Über 200-Tage-Linie {b.get('above200')} % · stärker als BTC über 90 Tage {b.get('beat_btc90')} %

[BTC Fear & Greed von Alternative.me](https://alternative.me/crypto/fear-and-greed-index/) · {s['sentiment'].get('value','–')} · separate Tagesmessung ohne Einfluss auf die Orders

Marktphase und Fundingfilter laufen als Kontrollmessung. Kontolimits greifen bei Kerzenschluss. Nur adaptive hat einen Einzelstopp.

[Kontodaten](state.json) · [Läufe](https://github.com/Achi1984/meridian/actions/workflows/young120.yml)
"""

if __name__=='__main__':
    s=json.loads(Path('ledger/state.json').read_text())
    if sys.argv[1]!=s['variant']: raise ValueError('wrong account')
    updated,events=observe(s,OKX())
    out=Path('result')
    out.mkdir()
    for key,value in [('state',updated),('events',events)]:
        (out/(key+'.json')).write_text(json.dumps(value,sort_keys=True,allow_nan=False)+'\n')
    (out/'Dashboard.md').write_text(board(updated))
    print(board(updated))
