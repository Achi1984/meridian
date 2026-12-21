"""Trend and breadth on settled UTC days. No future returns in decision frames."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from math import fsum, isfinite
from pathlib import Path
from statistics import median
import sys

DAY = 86400000
MIN_NAMES = 25
# Binance contracts quoted in multiples. Returns are invariant to a constant multiplier.
OKX = {'1000BONK':'BONK','1000FLOKI':'FLOKI','RAYSOL':'RAY'}


def dt(t):
    return datetime.fromtimestamp(t/1000,timezone.utc)


def month(t):
    return int(dt(t).replace(day=1,hour=0,minute=0,second=0,microsecond=0).timestamp()*1000)


def next_month(t):
    return month(month(t)+32*DAY)


def names(cap,t):
    """Select the snapshot fixed at the start of this UTC month."""
    if isinstance(cap,(list,tuple,set)):
        return sorted(set(cap)-{'BTC'})
    k=month(t)
    record=cap.get(str(k),cap.get(k))
    if not record:
        return []
    snapshot=int(datetime.strptime(record['date'],'%Y%m%d').replace(tzinfo=timezone.utc).timestamp()*1000)
    if snapshot+DAY>=k:
        raise ValueError('snapshot not known before month')
    return sorted(set(record['members'])-{'BTC'})


def label(x):
    return 'bull' if x>=60 else 'bear' if x<=40 else 'neutral'


def stats(series,t):
    # t marks the start of the decision day. The last permissible bar opens at t-1 day.
    try:
        px=[series[t-j*DAY] for j in range(1,201)]
    except KeyError:
        return None
    if not all(isfinite(x) and x>0 for x in px):
        return None
    slow=fsum(px)/200
    fast=fsum(px[:50])/50
    def point(a,b):
        return 0.5 if a==b else int(a>b)
    return (point(px[0],fast),point(px[0],slow),point(fast,slow),point(px[0],px[30]),
            100*(px[0]/px[30]-1),100*(px[0]/px[90]-1))


def frame(series,coins,t,previous=None):
    if t%DAY:
        raise ValueError('unaligned day')
    btc=stats(series.get('BTC',{}),t)
    xs=[s for c in sorted(set(coins)-{'BTC'}) if (s:=stats(series.get(c,{}),t))]
    n=len(xs)
    row=dict(day=t,asof=dt(t-DAY).date().isoformat(),count=n,btc=None,alts=None,score=None,
             above50=None,above200=None,beat_btc90=None,btc30=None,median30=None,
             btc_phase='unknown',alt_phase='unknown',raw='unknown',phase='unknown')
    if btc:
        b=25*sum(btc[:4])
        row.update(btc=b,btc_phase=label(b),btc30=round(btc[4],2))
    if n>=MIN_NAMES:
        breadth=[100*sum(x[j] for x in xs)/n for j in range(4)]
        a=fsum(breadth)/4
        row.update(alts=round(a,2),alt_phase=label(a),median30=round(median(x[4] for x in xs),2),
                   above50=round(100*sum(x[0]==1 for x in xs)/n,2),
                   above200=round(100*sum(x[1]==1 for x in xs)/n,2))
    if not btc or n<MIN_NAMES:
        return row
    raw=label(b) if label(b)==label(a) else 'neutral'
    confirmed=previous and previous['day']==t-DAY and previous['raw']==raw
    row.update(score=round((a+b)/2,2),beat_btc90=round(100*sum(x[5]>btc[5] for x in xs)/n,2),
               raw=raw,phase=raw if confirmed else 'neutral')
    return row


def normalize(daily):
    result={}
    for c,prices in daily.items():
        series={int(k):float(v) for k,v in prices.items() if v is not None}
        if any(t%DAY or not isfinite(x) or x<=0 for t,x in series.items()):
            raise ValueError('bad daily close '+c)
        result[c]=series
    return result


def history(daily,cap):
    series=normalize(daily)
    panels={}
    for t in range(min(map(int,cap)),next_month(max(map(int,cap))),DAY):
        panels[t]=frame(series,names(cap,t),t,panels.get(t-DAY))
    return panels


def current(feed,members,previous=None):
    """OKX feed108.OKX; reread both closes, never count intraday runs as days."""
    t=feed.now()//DAY*DAY
    live=feed.instruments()
    coins=names(members,t)
    prior=names(members,t-DAY)
    def read(c):
        inst=live.get(OKX.get(c,c))
        if not inst:
            return c,{}
        try:
            rows=feed._get('market/candles',instId=inst,bar='1Dutc',after=t,limit=201)
            prices={}
            for r in rows:
                when=int(r[0])
                if when in prices or when%DAY or when>=t or r[8]!='1':
                    raise ValueError('unconfirmed or duplicate')
                prices[when]=float(r[4])
            return c,prices
        except (ValueError,TypeError,IndexError,KeyError,OSError):
            return c,{}
    with ThreadPoolExecutor(4) as pool:
        series=dict(pool.map(read,sorted(set(coins+prior+['BTC']))))
    prev=frame(series,prior,t-DAY) if prior else previous
    return frame(series,coins,t,prev)


def compare(daily,cap,panels,start,end):
    """Diagnostic, daily equal weighting of the observed historical constituents."""
    btc=daily['BTC']
    b=[(start-DAY,100.)]
    a=[(start-DAY,100.)]
    coverage=[]
    for t in range(start,end,DAY):
        ratios=[s[t]/s[t-DAY] for c in names(cap,t)
                if (s:=daily.get(c)) and t in s and t-DAY in s]
        if len(ratios)<MIN_NAMES:
            raise ValueError('insufficient matched index coverage '+str(t))
        coverage.append(len(ratios))
        b.append((t,100*btc[t]/btc[start-DAY]))
        a.append((t,a[-1][1]*fsum(ratios)/len(ratios)))
    def metrics(curve):
        ts,peak=max(curve,key=lambda z:z[1])
        return dict(peak=dt(ts).date().isoformat(),net=round(curve[-1][1]-100,2),
                    from_peak=round(100*(curve[-1][1]/peak-1),2))
    return dict(btc=metrics(b),alts=metrics(a),
                lag=(max(b,key=lambda z:z[1])[0]-max(a,key=lambda z:z[1])[0])//DAY,
                min_names=min(coverage),max_names=max(coverage),
                days=dict(Counter(panels[t]['phase'] for t in range(start,end,DAY))))


def report(daily,cap,out):
    out=Path(out)
    out.mkdir(exist_ok=True,parents=True)
    daily=normalize(daily)
    panels=history(daily,cap)
    end=max(panels)+DAY
    comparisons={}
    lines=['# BTC und Altcoins · Marktphase im Rückblick','',
           'Binance USD-M, tägliche UTC-Schlusskurse bis '+dt(end-DAY).date().isoformat()+'. Dieser Rückblick endet mit dem letzten vollständigen Testmonat. Das aktuelle OKX-Signal wird getrennt ermittelt.','',
           '| Monate | Markt | Veränderung | Höchster Schluss | Abstand zum Hoch am Ende |',
           '|---|---|---:|---|---:|']
    for n in (12,18,24):
        start=end
        for _ in range(n):
            start=month(start-DAY)
        r=compare(daily,cap,panels,start,end)
        comparisons[n]=r
        for k,title in [('btc','BTC'),('alts','Altcoins')]:
            lines.append(f"| {n} | {title} | {r[k]['net']:+.2f} % | {r[k]['peak']} | {r[k]['from_peak']:+.2f} % |")
    lines+=['','| Monate | BTC-Hoch relativ zum Altcoin-Hoch in Tagen | Bullisch | Bärisch | Neutral | Unklar |','|---|---:|---:|---:|---:|---:|']
    for n,r in comparisons.items():
        d=r['days']
        lines.append(f"| {n} | {r['lag']:+d} | {d.get('bull',0)} | {d.get('bear',0)} | {d.get('neutral',0)} | {d.get('unknown',0)} |")
    lines+=['','Positive Zeitdifferenz bedeutet ein späteres BTC-Hoch. Hoch im jeweiligen Zeitfenster einschließlich Ausgangswert am Vorabend. Ein einzelner Zyklus belegt keine wiederkehrende Reihenfolge.','',
            f"Der Altcoin-Index gewichtet täglich die verfügbaren Kontrakte des historischen monatlichen Kapitalisierungskorbs gleich. Er verwendet {r['min_names']} bis {r['max_names']} Märkte mit beiden Tageskursen. Datenlücken und Delistings können die Rendite verzerren. Ohne Kosten und Funding, nur zur Einordnung der Marktlage. Der Index misst weder die gesamte Marktkapitalisierung noch eine handelbare Strategie.",'',
            '## Regel für die beiden Teilwerte','',
            'Vier Kriterien mit je 25 Punkten pro Markt. Schluss über dem 50-Tage-Mittel, Schluss über dem 200-Tage-Mittel, 50-Tage-Mittel über dem 200-Tage-Mittel und positive 30-Tage-Veränderung. Bei Gleichstand gibt es halbe Punkte. Bei den Altcoins zählt der Mittelwert über mindestens 25 Märkte mit je 200 lückenlosen Tagen. Anteil der Coins mit besserer 90-Tage-Rendite als BTC separat als Rotationshinweis.','',
            'Bullisch ab 60 und bärisch bis 40 Punkten, jeweils für BTC und Altcoins gemeinsam an zwei Tagen in Folge. Sonst neutral, bei fehlender Abdeckung unklar. Der Gesamtwert ist nur zur Anzeige gedacht. Das Signal eines UTC-Tages beruht ausschließlich auf vorangegangenen Tageskerzen. Die Schwellen sind Modellannahmen. Das Barometer beschreibt den Trend und misst keine Anlegerumfrage oder Umkehrwahrscheinlichkeit.','',
            '[Tagesdaten](barometer.json) · [Zeitfenster](peaks.json)']
    (out/'barometer.md').write_text('\n'.join(lines)+'\n')
    for name,value in [('barometer',panels),('peaks',comparisons)]:
        (out/(name+'.json')).write_text(json.dumps(value,sort_keys=True,allow_nan=False)+'\n')
    return panels


if __name__=='__main__':
    report(json.loads(Path(sys.argv[1]).read_text()),json.loads(Path(sys.argv[2]).read_text()),sys.argv[3])
