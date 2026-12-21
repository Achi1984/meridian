"""Historical BTC filter ablations and independent execution-cost observations."""
from datetime import datetime, timezone
from math import fsum
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paper133 import audit
from maker108.engine108 import BAR, FEE, MAKER, inspect_book
from rejected import group

LABELS = {'LS15':'VPIN', 'LS16':'Entropie', 'LS17':'VPIN + Entropie',
          'LS18':'Hurst', 'LS20':'Amihud'}
ERRORS = (ValueError, KeyError, TypeError, ArithmeticError, IndexError, AttributeError)


def check(valid):
    if not valid:
        raise ValueError('inconsistent observation')


def decode(receipt):
    raw = receipt['raw']
    check(isinstance(raw,str) and len(raw.encode()) <= audit.MAX_BUNDLE
          and receipt['blob_sha']==audit.blob_sha(raw))
    result = audit.decode(raw)
    check(isinstance(result,dict))
    return result


def strategy(data, variant, now, factor):
    # Frozen desk.replay uses maker 2 bp, taker 5 bp and exit slippage 2 bp.
    # Funding is a signed debit. Never subtract fees or funding from net twice.
    s = data[('quant-' if factor==1 else 'quant_stress-')+variant]
    check(s['variant']==variant and s['status']=='ok' and s['open']==0
          and s['missing_features']==[] and s['fills']==len(s['trades']))
    last = 0
    for t in s['trades']:
        at, through, end = t['entry_time'], t['through_ms'], t['exit_time']
        check(all(audit.integer(v,1) for v in (at,through,end,t['signal_time']))
              and at%BAR==end%BAR==0 and at-t['signal_time']==BAR
              and last<at<=through<at+BAR<=end<=now)
        last = end
        check(all(audit.number(t[k]) for k in ('entry','size','fees','net','funding'))
              and t['entry']>0 and t['size']>0 and type(t['side']) is int
              and t['side'] in (-1,1))
        entry = t['entry']*t['size']
        out = entry+t['side']*(t['net']+t['fees']+t['funding'])
        check(out>0 and abs(t['fees']-factor*(entry*.0002+out*.0005))<1e-7)
    net = fsum(t['net'] for t in s['trades'])
    check(audit.number(s['equity']) and abs(s['equity']-1000-net)<1e-7)
    return dict(count=len(s['trades']),net=net,fees=fsum(t['fees'] for t in s['trades']),
                funding_paid=fsum(t['funding'] for t in s['trades']))


def decision(f, key):
    if key in ('LS15','LS16','LS17') and f.get('flow_verified') is not True:
        return None
    if key=='LS18' and not audit.number(f.get('hurst')):
        return None
    if key=='LS20' and not all(audit.number(f.get(k)) for k in ('amihud','limit')):
        return None
    allowed = f['checks'][key]
    check(type(allowed) is bool)
    if key=='LS18':
        check(allowed==(f['hurst']<.45))
    if key=='LS20':
        check(allowed==(f['amihud']<=f['limit']))
    return allowed


def history(receipt, now):
    data = decode(receipt)
    ref = strategy(data,'LS11-ref',now,1)
    trades = data['quant-LS11-ref']['trades']
    check(trades)
    rows = []
    for key in LABELS:
        try:
            actual = strategy(data,key,now,1)
            skipped, missing = [], 0
            for t in trades:
                allowed = decision(data['features'][str(t['entry_time'])],key)
                if allowed is None:
                    missing += 1
                elif not allowed:
                    skipped.append(t['net'])
            check(all(decision(data['features'][str(t['entry_time'])],key) is True
                      for t in data['quant-'+key]['trades']))
            row = dict(key=key, **actual, delta=actual['net']-ref['net'], unknown=missing,
                       ignored=len(skipped), missed_profit=fsum(x for x in skipped if x>0),
                       avoided_loss=fsum(-x for x in skipped if x<0))
        except ERRORS:
            rows.append(dict(key=key, unavailable=True))
            continue
        rows.append(row)
    for result in [ref]+rows:
        if result.get('unavailable'):
            continue
        try:
            result['stress'] = strategy(data,result.get('key','LS11-ref'),now,2)['net']
        except ERRORS:
            result['stress'] = None
    return dict(ref=ref,rows=rows,last_exit_ms=trades[-1]['exit_time'],blob_sha=receipt['blob_sha'])


def execution(book, now):
    # Top ten levels only. Conservative lower bound on displayed depth.
    check(audit.integer(book['time'],1) and audit.integer(book['T'],1)
          and book['time']<=now and audit.integer(book['seqId']))
    for side in ('bids','asks'):
        check(1<=len(book[side])<=10 and all(len(level)==2 and
              all(audit.number(v) and v>0 for v in level) for level in book[side]))
    metrics = inspect_book(book,book['bids'][0][0],1)
    depth = min(metrics['bid_usdt'],metrics['ask_usdt'])
    flags = []
    if now-book['time']>audit.HOUR:
        flags.append('veraltet')
    if metrics['spread_bp']>8:
        flags.append('Spread')
    if depth<5000:
        flags.append('Tiefe unbelegt')
    costs = {}
    for amount in (100,1000):
        quantity = 0.
        cash = float(amount)
        for price,size in book['asks']:
            spend = min(price*size,cash)
            quantity += spend/price
            cash -= spend
        proceeds = 0.
        for price,size in book['bids']:
            sold = min(quantity,size)
            proceeds += price*sold
            quantity -= sold
        costs[str(amount)] = (amount-proceeds+FEE*(amount+proceeds)
                              if cash==0 and quantity==0 else None)
    if costs['1000'] is None:
        flags.append('Volumen fehlt')
    return dict(time=book['time'],spread_bp=metrics['spread_bp'],min_depth=depth,
                taker_cost=costs,flags=flags)


def analyze(inputs, observer, now_ms):
    result = dict(history=None,depth={},shadow=None,passive_fee_bp=(MAKER+FEE)*10000)
    try:
        result['history'] = history(inputs.get('history'),now_ms)
    except ERRORS:
        pass
    try:
        depth = decode(inputs.get('depth'))
        result['depth_sha'] = inputs['depth']['blob_sha']
    except ERRORS:
        depth = {}
    for coin in ('ETH','SOL','LTC'):
        try:
            result['depth'][coin] = execution(depth[coin],now_ms)
        except ERRORS:
            result['depth'][coin] = None
    if (observer and observer.get('source')=='independent_shadow'
            and observer.get('version')=='V12.136'
            and audit.integer(observer.get('observed_until'),1)
            and observer['observed_until']<=now_ms):
        summary = group(observer['rows'],now_ms,True,observer['observed_until'])
        result['shadow'] = {k:summary[k] for k in ('valued','delta_usdt','stress_delta_usdt')}
    return result


def fmt(value):
    return '–' if value is None else f'{value:.2f}'.replace('.',',')


def render(result):
    h = result['history']
    lines = ['## V12.141 · BTC-Einstiegsfilter', '']
    if not h:
        lines += ['Kein prüfbarer historischer Vergleich.', '']
    else:
        ref=h['ref']
        date=datetime.fromtimestamp(h['last_exit_ms']/1000,timezone.utc).strftime('%d.%m.%Y')
        lines += [f"Entwicklungsdaten · letzter LS11-Ausstieg {date} UTC · je 1.000 USDT simuliert. "
                  "Netto inklusive modellierter Gebühren, Slippage und Funding. "
                  "Stress verdoppelt Gebühren und Slippage.", '',
                  '| Modell | Trades | Netto | Δ LS11 | Stress | Gewinn verpasst | Verlust vermieden | Unklar |',
                  '|---|---:|---:|---:|---:|---:|---:|---:|',
                  f"| LS11 | {ref['count']} | {fmt(ref['net'])} | – | {fmt(ref['stress'])} | – | – | – |"]
        for r in h['rows']:
            label = r['key']+' '+LABELS[r['key']]
            if r.get('unavailable'):
                lines.append(f'| {label} | – | – | – | – | – | – | – |')
            else:
                lines.append(f"| {label} | {r['count']} | {fmt(r['net'])} | {fmt(r['delta'])} | "
                             f"{fmt(r['stress'])} | {fmt(r['missed_profit'])} | "
                             f"{fmt(r['avoided_loss'])} | {r['unknown']} |")
        lines += ['', 'Δ vergleicht ganze Modellläufe. Entgangene Gewinne und vermiedene Verluste '
                  'bewerten nur abgelehnte LS11-Abschlüsse mit bekannten Eingangsmerkmalen. '
                  'Andere Positionsgrößen und Folgeeinstiege verändern die Differenz. '
                  'Keine Wertung als laufende Paper-Trades.', '']
    lines += ['## V12.144 · Liquidität und Kosten', '',
              '| Markt | UTC | Spread bp | Tiefe USDT | Kosten 100 | Kosten 1.000 | Hinweis |',
              '|---|---|---:|---:|---:|---:|---|']
    for coin,r in result['depth'].items():
        if not r:
            lines.append(f'| {coin} | – | – | – | – | – | fehlt |')
            continue
        when=datetime.fromtimestamp(r['time']/1000,timezone.utc).strftime('%d.%m. %H:%M')
        lines.append(f"| {coin} | {when} | {fmt(r['spread_bp'])} | {fmt(r['min_depth'])} | "
                     f"{fmt(r['taker_cost']['100'])} | {fmt(r['taker_cost']['1000'])} | "
                     f"{', '.join(r['flags']) or 'Stichprobe'} |")
    lines += ['', 'Sofortiger Kauf und Verkauf im selben Buch, je 7 bp Taker-Gebühr, inklusive '
              'Spread und sichtbarer Preisstufen. Tiefe der dünneren Seite bis 20 bp, maximal '
              'zehn Stufen. Hinweise bei mehr als 8 bp Spread oder unter 5.000 USDT belegter Tiefe. '
              'Momentaufnahme ohne Handelsfreigabe.']
    if result['shadow']:
        s=result['shadow']
        lines += ['', f"Unabhängige passive Beobachtung · {s['valued']} bewertete Fälle · "
                  f"Netto {fmt(s['delta_usdt'])} USDT · Stress {fmt(s['stress_delta_usdt'])} USDT. "
                  "2 bp Maker und 7 bp Taker, Funding mit angenähertem Markpreis."]
    return '\n'.join(lines)
