"""Public data only, daily UTC decisions. No ledger reads or writes."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
from urllib.request import Request,urlopen
from bar120 import DAY,dt,month,names,OKX as ALIAS
from feed108 import OKX
from fetch126 import cap
from model126 import indicator
from alerts132 import dominance,enrich,panel

def optional(url,selector):
    try:
        with urlopen(Request(url,headers={'User-Agent':'Meridian-Research/1.0'}),timeout=10) as r:
            return selector(json.load(r))
    except Exception: return None

def global_share(x,now):
    d=x['data']
    v=float(d['market_cap_percentage']['btc'])
    if 0<v<100 and 0<=now-int(d['updated_at'])*1000<DAY: return v

def read(f,c,day):
    inst=f.instruments().get(ALIAS.get(c,c))
    data={}
    if inst:
        try:
            for r in f._get('market/candles',instId=inst,bar='1Dutc',after=day,limit=210):
                t=int(r[0])
                if t%DAY or t>=day or t in data or r[8]!='1': raise ValueError('bad daily bar')
                data[t]=float(r[4])
        except (IndexError,ValueError,TypeError,OSError,KeyError): return c,{}
    return c,data

def collect(f):
    now=f.now()
    day=now//DAY*DAY
    k=month(day)
    caps={t:cap(t) for t in (month(k-DAY),k)}
    f.instruments()
    coins=sorted(set(names(caps,day)+names(caps,day-7*DAY)+['BTC','ETH']))
    with ThreadPoolExecutor(4) as pool:
        closes=dict(pool.map(lambda c:read(f,c,day),coins))
    mood=optional('https://api.alternative.me/fng/?limit=5&format=json',
                  lambda x:{int(r['timestamp'])*1000:int(r['value']) for r in x['data'] if 0<=int(r['value'])<=100}) or {}
    dom=dominance(now,optional)
    prior=indicator(closes,caps,mood,day-DAY,None,None)
    week=indicator(closes,caps,mood,day-7*DAY,None,None)
    b=indicator(closes,caps,mood,day,prior,week)
    b.update(fetched=now,**dom,fear_today=mood.get(day),source=caps[k]['source'])
    return b

def fmt(v):
    return '–' if v is None else f'{v:.2f}'

def board(b):
    heading={'bull':'🟢 Bullenmarkt','bear':'🔴 Bärenmarkt','neutral':'🟡 Übergang','unknown':'⚪ Daten fehlen'}[b['phase']]
    season={'alts':'Altcoins führen','btc':'BTC führt','mixed':'Gemischt','unknown':'Offen'}[b['season']]
    early='Ja' if b['watch'] else 'Nein'
    if any(b[key] is None for key in ('breadth7','btc30','ethbtc30','beat_btc90')): early='Unklar'
    return f"""# Meridian · {heading}

**{fmt(b['score'])} / 100** · Tagesdaten bis {b['asof']} UTC · {b['count']} auswertbare Altcoins

Abruf {dt(b['fetched']):%d.%m.%Y %H:%M} UTC · Nach 30 Stunden als veraltet behandeln.

| Messwert | Wert |
|---|---:|
| Bitcoin | {fmt(b['btc'])} / 100 |
| Altcoins | {fmt(b['alts'])} / 100 |
| Über 200-Tage-Linie | {fmt(b['above200'])} % |
| Anteil über 50-Tage-Linie, Veränderung in 7 Tagen | {fmt(b['breadth7'])} Pp. |
| BTC in 30 Tagen | {fmt(b['btc30'])} % |
| ETH/BTC in 30 Tagen | {fmt(b['ethbtc30'])} % |
| Stärker als BTC in 90 Tagen | {fmt(b['beat_btc90'])} % |
| Relative Marktphase im Meridian-Korb | {season} |
| BTC-Dominanz gesamt · {b['provider']} · {dt(b['provider_ms']).strftime('%d.%m. %H:%M UTC') if b['provider_ms'] else 'kein aktueller Wert'} | {fmt(b['global_share'])} % |
| [BTC-Anteil Top 100]({b['source']}) vor Monatsbeginn | {fmt(b['dom100'])} % |
| Veränderung zum Vormonat | {fmt(b['dom_change'])} Pp. |
| [Fear & Greed](https://alternative.me/crypto/fear-and-greed-index/) heute | {fmt(b['fear_today'])} |

**Frühe Erholung möglich · {early} · {b['passed']}/4**

{panel(b)}

[Wechselkonto](https://github.com/Achi1984/meridian/blob/v12-phase-switch/Dashboard.md) · [Bullenmarkt-Long](https://github.com/Achi1984/meridian/blob/v12-phase-bull/Dashboard.md)

Beobachtung bei fallendem BTC über 30 Tage, steigendem ETH/BTC, mindestens 10 Prozentpunkten mehr Coins über der 50-Tage-Linie in einer Woche und mindestens der Hälfte stärker als BTC über 90 Tage. Kein Orderauftrag. Fehlende Werte erscheinen als Strich.

[5-Jahres-Studie](https://github.com/Achi1984/meridian/blob/v12-report126/Study.md) · [Reversal-Konten](https://github.com/Achi1984/meridian/blob/v12-reversal-board/Dashboard.md) · [Young fest](https://github.com/Achi1984/meridian/blob/v12-young-fixed/Dashboard.md) · [Young adaptiv](https://github.com/Achi1984/meridian/blob/v12-young-adaptive/Dashboard.md)
"""

if __name__=='__main__':
    path=Path('ledger/barometer.json')
    b=enrich(collect(OKX()),json.loads(path.read_text()) if path.exists() else {})
    out=Path('result')
    out.mkdir()
    (out/'Dashboard.md').write_text(board(b))
    (out/'barometer.json').write_text(json.dumps(b,allow_nan=False))
