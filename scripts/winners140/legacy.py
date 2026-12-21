"""V12.143. Reconcile selected historical families independently of live accounts."""
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paper133 import audit

FILES = ('btc-compound-paper.json', 'top100-runner-paper.json',
         'top100-runner-stable-ab-state.json')
ARMS = {
    FILES[0]: {f'{side}-{mode}':f'BTC {side} {mode}'
               for side in ('Short','Long') for mode in ('compound','fixed')},
    FILES[1]: {'runner':'Top 100'},
    FILES[2]: {'baseline':'Top 100 A · alle', 'excludeUsdStablecoins':'Top 100 B · ohne USD-Stablecoins'}
}


def require(b):
    if not b:
        raise ValueError('inconsistent legacy snapshot')


def num(v):
    require(type(v) in (str,int,float) and math.isfinite(float(v)))
    return float(v)


def same(a,b):
    require(abs(num(a)-num(b)) <= 1e-7)


def btc(data, arm, stamp):
    side, mode = arm.split('-')
    sign = 1 if side=='Long' else -1
    bot = data['bots'][side]
    ledger = bot[mode]
    start, end = data['start'], data['cursor']
    trades, pos = bot['trades'], bot['position']
    require(data['instrument']=='BTC-USDT-SWAP' and data['version']==1
            and data['phase']=='running' and audit.integer(start,1)
            and audit.integer(end,start) and end<=stamp and isinstance(trades,list)
            and audit.integer(ledger['closed']) and len(trades)==ledger['closed'])
    prior = start-1
    nets, covered, fees = [], [], []
    for t in trades:
        require(audit.integer(t['entryBar'],prior+1)
                and audit.integer(t['exitBar'], t['entryBar']) and t['exitBar']<end)
        seen=t.get('exitObservedAt',stamp)
        require(audit.integer(seen,t['exitBar']) and seen<=stamp)
        for key in ('entryKnownBy','entryObservedAt'):
            if key in t:
                require(audit.integer(t[key],t['entryBar']) and t[key]<=seen)
        prior = t['exitBar']
        enter, out = num(t['entry']), num(t['exit'])
        fee, funding, net = (num(t[k][mode]) for k in ('fees','funding','net'))
        require(min(enter,out,fee)>0)
        qty = fee/(.0005*(enter+out))
        same(qty*sign*(out-enter) - fee + funding,net)
        nets.append(net)
        if t.get('unverifiedFundingHours') == []:
            covered.append(net)
            fees.append(fee)
    balance, equity = num(ledger['balance']), num(ledger['equity'])
    same(1000+math.fsum(nets),balance)
    if pos is None:
        same(balance,equity)
    else:
        require(audit.integer(pos['at'],prior+1) and pos['at']<end
                and min(num(pos['qty'][mode]),num(pos['entry']))>0)
    require(num(ledger['peak'])>=max(1000,equity) and 0<=num(ledger['drawdown'])<=1)
    complete = len(covered)==len(trades)
    warnings = []
    if not complete:
        warnings.append('funding_gaps')
    if pos is not None:
        warnings.append('unverified_open_mark')
    if 'Archiviert' in bot.get('decision',{}).get('reason',''):
        warnings.append('entry_archived')
    total = balance-1000 if complete and pos is None else None
    return dict(start_ms=start, observed_ms=end, closed=len(trades), open=int(pos is not None),
                total_net_usdt=total, realized_net_usdt=balance-1000 if complete else None,
                covered_closed=len(covered), covered_realized_usdt=math.fsum(covered) if covered else None,
                covered_stress_usdt=math.fsum(covered)-math.fsum(fees) if covered else None,
                stress_total_usdt=total-math.fsum(fees) if total is not None else None,
                max_drawdown_pct=100*num(ledger['drawdown']) if complete and pos is None else None,
                warnings=warnings)


def runner(data, arm, stamp):
    if arm=='runner':
        require('runnerCoverage' in data and 'accounts' not in data)
    else:
        require(set(data['accounts'])==set(ARMS[FILES[2]]) and data['excludedUsdPegs'])
    a = data if arm=='runner' else data['accounts'][arm]
    start = a['startedAt']
    positions, closed = a['positions'],a['closed']
    require(audit.integer(start,1) and start==data['startedAt']<=stamp and a['asOf']==stamp
            and num(a['feeBpsPerSide'])==20 and isinstance(closed,list)
            and isinstance(positions,dict) and len(positions)<=5
            and all(k==p['symbol'] for k,p in positions.items()))
    used, profits, marks, invested = set(), [], [], []
    for i,t in enumerate(closed+list(positions.values())):
        settled = i<len(closed)
        event, buy = t['eventId'],t['entryQuote']
        require(isinstance(event,str) and event and event not in used
                and audit.integer(t['entryAt'],start) and t['entryAt']<=stamp
                and t['entryAt']==buy['bookTimeMs'] and t['symbol']==buy['instrument']
                and buy['quote']=='USDT' and buy['status']=='observed' and buy['ordersSent']==0
                and buy['evaluation']=='same_snapshot_paper' and num(buy['feeBpsAssumption'])==20
                and num(buy['budget'])==100)
        used.add(event)
        cost, qty, acquired = num(t['costUSDT']), num(t['sellBase']), num(buy['buyBase'])
        require(0<cost<=100 and qty>0 and num(buy['unsellableBaseDust'])>=0)
        same(cost+num(buy['unspentQuote']),100)
        same(num(buy['buyFeeBase']),acquired*.002)
        same(qty,buy['sellBase'])
        same(qty+num(buy['unsellableBaseDust']),acquired*.998)
        quote = t.get('lastExitQuote')
        if not settled:
            require('exitAt' not in t)
            invested.append(cost)
            if not quote or stamp-quote['at']>60000:
                continue
        require(audit.integer(quote['at'], t['entryAt']+1) and quote['at']<=stamp)
        same(qty,quote['fullSizeBase'])
        value = num(quote['netUSDT'])
        require(value>0)
        same(value,num(quote['grossUSDT'])*.998)
        if settled:
            require(t['exitAt']==quote['at'])
            same(value-cost,t['netPnlUSDT'])
            profits.append(value-cost)
        else:
            marks.append(value)
    realized = math.fsum(profits)
    cash = num(a['cashUSDT'])
    same(cash,1000+realized-math.fsum(invested))
    complete = len(marks)==len(positions)
    return dict(start_ms=start, observed_ms=stamp, closed=len(closed), open=len(positions),
                total_net_usdt=cash+math.fsum(marks)-1000 if complete else None,
                realized_net_usdt=realized, covered_closed=len(profits),
                covered_realized_usdt=realized if profits else None,
                warnings=[] if complete else ['missing_full_size_exit'])


def report(bundle, now_ms):
    require(audit.integer(now_ms,1) and isinstance(bundle,dict))
    rows = []
    for path, arms in ARMS.items():
        entry = bundle.get(path)
        data = None
        try:
            raw = entry['raw']
            require(isinstance(raw,str) and len(raw.encode())<=16*1024*1024
                    and audit.blob_sha(raw)==entry['blob_sha'])
            data = audit.decode(raw)
        except (ValueError,TypeError,KeyError,RecursionError):
            pass
        for arm,name in arms.items():
            row = dict(branch='legacy-'+arm, role='legacy', name=name, path=path,
                       health='missing' if entry is None else 'invalid',
                       initial_usdt=1000, total_net_usdt=None, realized_net_usdt=None,
                       stress_total_usdt=None, max_drawdown_pct=None, return_pct=None,
                       closed=None, open=None, warnings=[], eligible=False)
            rows.append(row)
            try:
                stamp = data['asOf']
                require(audit.integer(stamp,1) and stamp<=now_ms)
                parser = btc if path==FILES[0] else runner
                values = parser(data,arm,stamp)
                net = values['total_net_usdt']
                age = 2*audit.HOUR if parser is btc else audit.HOUR
                row.update(values, source_blob_sha=entry['blob_sha'],
                           health='fresh' if now_ms-values['observed_ms']<=age else 'stale',
                           return_pct=net/10 if net is not None else None)
            except (ValueError,KeyError,TypeError,ArithmeticError,AttributeError,IndexError):
                continue
    return rows


def render(rows):
    def money(x):
        return '–' if x is None else f'{x:+.2f}'.replace('.',',')
    lines = ['## Ältere Paperkonten · USDT','',
             'Je 1.000 USDT Startkapital. Varianten überschneiden sich und werden separat ausgewiesen.',
             '', '| Konto | Netto gesamt | Realisiert mit Beleg | Stress¹ | Belegt / Zu | Offen | Stand |',
             '|---|---:|---:|---:|---:|---:|---|']
    for r in rows:
        label = dict(fresh='aktuell',stale='veraltet',invalid='ungültig',missing='fehlt')[r['health']]
        if 'entry_archived' in r['warnings']:
            label += ' · archiviert'
        if 'funding_gaps' in r['warnings']:
            label += ' · Fundinglücke'
        url = 'https://github.com/Achi1984/meridian/blob/paper-dashboard-data/'+r['path']
        n = r['closed']
        coverage = '–' if n is None else f"{r['covered_closed']} / {n}"
        opened = '–' if n is None else str(r['open'])
        lines.append(f"| [{r['name']}]({url}) | {money(r['total_net_usdt'])} | "
                     f"{money(r.get('covered_realized_usdt'))} | {money(r.get('covered_stress_usdt'))} | {coverage} | {opened} | {label} |")
    lines += ['', 'Realisiert mit Beleg umfasst nur Abschlüsse mit nachvollzogener Gebührenrechnung '
              'und bei BTC bestätigter Funding-Abdeckung laut Journal. Lücken, ungeprüfte offene BTC-Bewertungen '
              'und fehlende aktuelle Verkaufskurse lassen das Gesamtergebnis offen. '
              'Die Vergleichskonten bleiben außerhalb der Portfolioauswahl.', '',
              '¹ Dieselben BTC-Abschlüsse mit doppelten Gebühren, Slippage und Funding unverändert. '
              'Bei Top 100 fehlt die Neuberechnung der handelbaren Stückzahl.', '']
    return '\n'.join(lines)
