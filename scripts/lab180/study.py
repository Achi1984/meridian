"""V177-179. Separate equal-weight replays, no live state."""
from concurrent.futures import ThreadPoolExecutor
from math import fsum,isclose
import json
from pathlib import Path
import sys
import os
import time
import history
from history import BAR,DAY
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lab170'))
import nightly
from paper import _side
from risk170 import exit_fill

NAMES={'all':'Alle Ausbrüche','matched':'Vollständige Daten','oi':'Volumen + Buch + OI','early':'Zusätzlich früher Ausstieg'}


NAMES['reverse']='Gegenrichtung Volumen + Buch + OI (explorativ)'


def confirmed(row,side):
    return (None not in row.values() and side*(row['buy_share']-.5)>=.049999999
            and side*(row['bid_share']-.5)>0 and row['oi_change']>0)


def weak(row,side):
    return (None not in row.values() and side*(row['buy_share']-.5)<0
            and side*(row['bid_share']-.5)<0)


def simulate(c,bars,rates,hits,start,end,amount,features):
    # The preceding interval can trigger a profitable exit only at this open.
    trades=[]
    curve=[]
    pos=None
    realized=0.
    for b in bars:
        t=b['time']
        if not start<=t<end:
            continue
        if pos:
            pos['funding']-=pos['side']*pos['qty']*b['open']*rates.get(t,0.)
        elif t in hits and amount+realized>0:
            s=hits[t]
            entry=b['open']
            pos=dict(coin=c,side=s,at=t,entry=entry,qty=min(amount*.25,amount+realized)/entry,
                     stop=entry*(1-s*.015),funding=0.)
        unreal=0.
        if pos:
            s=pos['side']
            at_open=s*pos['qty']*(b['open']-pos['entry'])+pos['funding']-nightly.COST*pos['qty']*(pos['entry']+b['open'])
            if t>pos['at'] and at_open>0 and weak(features[t],s):
                price,reason=b['open'],'flow'
            else:
                price=exit_fill(s,pos['stop'],b)
                reason='stop' if price is not None else 'time' if t+BAR==pos['at']+16*BAR else 'boundary' if t+BAR==end else None
                if price is None:
                    price=b['close']
            gross=s*pos['qty']*(price-pos['entry'])
            cost=nightly.COST*pos['qty']*(price+pos['entry'])
            unreal=gross+pos['funding']-cost
            if reason:
                trades.append(dict(**pos,bar=t,price=price,reason=reason,gross=gross,cost=cost,net=unreal))
                realized+=unreal
                unreal=0.
                pos=None
        curve.append(realized+unreal)
    return trades,curve


def account(c,bars,rates,features,start,end,amount):
    i=(start-bars[0]['time'])//BAR
    if i<97 or [b['time'] for b in bars[i-97:i+(end-start)//BAR]]!=list(range(start-97*BAR,end,BAR)):
        raise ValueError('volume history')
    raw={}
    for j,t in enumerate(range(start,end,BAR),i):
        side=_side(bars[j-97:j])
        if side:
            raw[t]=side
    valid={t:s for t,s in raw.items() if None not in features[t].values()}
    hits={t:s for t,s in valid.items() if confirmed(features[t],s)}
    out={}
    for mode,candidates in [('all',raw),('matched',valid),('oi',hits),('early',hits),
                            ('reverse',{t:-s for t,s in hits.items()})]:
        args=(c,bars,rates,candidates,start,end,amount)
        rows,curve=simulate(*args,features) if mode=='early' else nightly.simulate(*args)
        if len(curve)*BAR!=end-start or not isclose(curve[-1],fsum(r['net'] for r in rows),abs_tol=1e-8):
            raise ValueError('trade/mark mismatch')
        out[mode]=(rows,curve,len(candidates))
    return out


def combine(markets,expected):
    if len(markets)!=expected:
        raise ValueError('incomplete universe')
    result={}
    for mode in NAMES:
        legs=[values[mode] for values in markets.values()]
        rows=[r for trades,_,_ in legs for r in trades]
        sums={key:fsum(r[key] for r in rows) for key in ('net','cost','gross','funding')}
        net=sums['net']
        high=1000.
        dd=0.
        for marks in zip(*(curve for _,curve,_ in legs),strict=True):
            equity=1000+fsum(marks)
            high=max(high,equity)
            dd=max(dd,100*(1-equity/high))
        result[mode]=dict(**sums,dd=dd,signals=sum(n for _,_,n in legs),count=len(rows),
            early=sum(r['reason']=='flow' for r in rows),stress=net-sums['cost'],
            without3=net-fsum(sorted([r['net'] for r in rows if r['net']>0],reverse=True)[:3]),
            per_market={c:dict(net=fsum(x['net'] for x in v[mode][0]),count=len(v[mode][0])) for c,v in markets.items()})
    return result


def annual():
    windows={n:{} for n in (90,180,365)}
    sources={}
    for coin in ('BTC','ETH','SOL'):
        b,r,f,sources[coin]=history.load(coin)
        for n in windows:
            windows[n][coin]=account(coin,b,r,f,history.END-n*DAY,history.END,1000/3)
    return dict(end=history.END,sources=sources,windows={str(n):combine(w,3) for n,w in windows.items()})


def twenty():
    import universe
    end=(time.time_ns()//1000000//DAY-1)*DAY
    start=end-24*DAY
    sources={}
    markets={}
    for c,b,r,f,e in universe.load(start,end):
        markets[c]=account(c,b,r,f,start,end,50.)
        sources[c]=e
        print('V178',len(markets),c,flush=True)
    return dict(end=end,sources=sources,windows={'24':combine(markets,20)})


def render(doc,kind):
    long=kind=='annual'
    lines=['# Meridian · '+('V12.177 · Jahrestest' if long else 'V12.178 · 20 liquide Märkte'),'',
           ('BTC, ETH und SOL auf Binance USD-M. Überlappende Zeiträume. Handelsplatz weicht vom Paperkonto ab.'
            if long else 'OKX-Swaps mit Binance-Signalen. Rückblickende Auswahl nach aktuellem Umsatz und Datenverfügbarkeit. '
            'Die Auswahl kann ausgeschiedene Märkte übersehen und spätere Umsatzinformationen enthalten.'),
           '',f"Bis {nightly.date(doc['end'])} UTC exklusiv. Je 1.000 USDT, gleiche Startanteile. "
           '25 % je Anteil, eine Position pro Markt. Stopp 1,5 %, maximal vier Stunden. '
           'Je Seite 5 bp Gebühr und 3 bp Slippage plus tatsächliche Fundingraten zum Kerzeneröffnungskurs. '
           'Stress verdoppelt Handelskosten bei gleichen Mengen. Ohne drei entfernt bis zu drei größte Nettogewinner.',
           '', 'V12.179 schließt bei positivem Netto zum nächsten Eröffnungskurs, wenn Taker und Buch gegen die Position drehen. '
           'Fehlende Messungen sperren gefilterte Einstiege. Die Kontrolle nutzt dieselben vollständigen Zeitpunkte.',
           '', 'Märkte · '+', '.join(doc['sources'])]
    for n,w in doc['windows'].items():
        lines+=['',f'## {n} Tage','','| Variante | Signale | Trades | Früh | Brutto | Kosten | Funding | Netto | Stress | Ohne drei | DD % |',
                '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for k,r in w.items():
            lines.append(f"| {NAMES[k]} | {r['signals']} | {r['count']} | {r['early']} | {r['gross']:+.2f} | {r['cost']:.2f} | {r['funding']:+.2f} | {r['net']:+.2f} | {r['stress']:+.2f} | {r['without3']:+.2f} | {r['dd']:.2f} |")
        if long:
            lines+=['','Vollständige Messpunkte und fehlende Buchwerte nach erstem Ausschlussgrund',
                    '', '| Markt | Vollständig | Dateifehler | Kein Paar | Veraltet | Zu wenige | Statisch | Spread |',
                    '|---|---:|---:|---:|---:|---:|---:|---:|']
            for coin,source in doc['sources'].items():
                d=source['windows'][n]
                counts=[str(d['book_missing'].get(k,0)) for k in
                        ('file_error','no_pair','stale','sparse','static','spread')]
                lines.append(f"| {coin} | {d['complete']}/{d['expected']} | "+' | '.join(counts)+' |')
    return '\n'.join(lines+['',f'[Quellen und Einzelergebnisse]({kind}.json)',''])


if __name__=='__main__':
    kind=sys.argv[1]
    result={'annual':annual,'twenty':twenty}[kind]()
    result.update(run=os.environ['GITHUB_RUN_ID'],commit=os.environ['GITHUB_SHA'])
    out=Path('result')/kind
    out.with_suffix('.json').write_text(json.dumps(result,allow_nan=False,indent=2)+'\n')
    out.with_suffix('.md').write_text(render(result,kind))
    print(render(result,kind))
