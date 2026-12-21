"""Public OKX reads only. Trade simulation uses fresh executable sides."""
from pathlib import Path
from datetime import datetime, timezone
from math import isfinite
import json
import sys
import time
from sources import read
from engine import BOTS, ALLOWED, advance


def api(path, sym):
    if sym not in ALLOWED:
        raise ValueError('unknown asset')
    inst = sym+'-USDT-SWAP'
    result = read('https://www.okx.com/api/v5/'+path+('&' if '?' in path else '?')+'instId='+inst)
    if result['code']!='0' or not result['data'] or any(r['instId']!=inst for r in result['data']):
        raise ValueError('bad instrument feed')
    return result['data']


INTERVALS = {3600,7200,14400,21600,28800}


def funding(rows, first, through, cadence):
    rates = {int(r['fundingTime'])//1000:float(r['realizedRate']) for r in rows
             if r['realizedRate'] and first<=int(r['fundingTime'])//1000<=through}
    if not rates or min(rates)!=first or max(rates)!=through:
        raise ValueError('missing settlement')
    if cadence not in INTERVALS or set(rates)!=set(range(first,through+1,cadence)):
        raise ValueError('funding gap')
    if not all(map(isfinite,rates.values())):
        raise ValueError('invalid rate')
    return sum(rates.values())


def market(sym,p):
    current = api('public/funding-rate',sym)[0]
    quote = api('market/ticker',sym)[0]
    now = int(time.time())
    stamp = int(quote['ts'])//1000
    due = int(current['fundingTime'])//1000
    cadence = int(current['nextFundingTime'])//1000-due
    if cadence not in INTERVALS:
        raise ValueError('unsupported settlement cadence')
    if (not 0<=now-stamp<=90 or not 0<=now-int(current['ts'])//1000<=180
            or not now<due<=now+8*3600 or (p and stamp<=p['updated'])):
        raise ValueError('stale ticker or settlement')
    bid,ask = float(quote['bidPx']),float(quote['askPx'])
    volume = float(quote['volCcy24h'])*bid
    if not (0<bid<=ask and isfinite(ask) and isfinite(volume)):
        raise ValueError('bad quote')
    cost = 0.
    if p:
        data = api('public/funding-rate-history?limit=400',sym)
        # Compare ALL settlements since the prior mark, including any outside
        # the forecast. Reconstruct a shorter interval only if fully observed.
        actual = [int(x['fundingTime'])//1000 for x in data
                  if p['updated'] < int(x['fundingTime'])//1000 <= stamp]
        first, step = p['next'], p['cadence']
        if step not in INTERVALS or due<first or len(set(actual))!=len(actual):
            raise ValueError('inconsistent funding cursor')
        if due==first:
            if actual:
                raise ValueError('unexpected early settlement')
        else:
            # The next forecast applies after due. Prefer the previously
            # recorded schedule if it accounts for every realized row.
            for interval in (step, min(step,cadence)):
                if (due-first)%interval==0 and set(actual)==set(range(first,due,interval)):
                    cost = funding(data,first,due-interval,interval)
                    break
            else:
                raise ValueError('unverified schedule change')
    return dict(bid=bid,ask=ask,time=stamp,next=due,cadence=cadence,rates=cost,volume=volume)


def display(s):
    bot = s['bot']
    when = datetime.fromtimestamp(s['last'],timezone.utc).isoformat()
    rows = s['closed']+list(s['positions'].values())
    costs = sum(x['cost'] for x in rows)
    paid = sum(x['funding'] for x in rows)
    lines = [f"# {bot} · {BOTS[bot]}",'',f"Paper · {when} · MR-Daten {s['source']}",'',
             f"Start 1.000 USDT · Equity {s['equity']:.2f} · Netto {s['equity']-1000:+.2f}",
             f"Kosten inkl. Ausstiegsreserve {costs:.3f} · Funding {paid:+.3f} · Netto bei doppelten Kosten {s['equity']-1000-costs:+.3f}",
             f"Maximaler Rückgang {100*s['max_dd']:.2f} % · Offen {len(s['positions'])} · Geschlossen {len(s['closed'])}",
             '',s['status'], '', '## Positionen']
    for p in list(s['positions'].values())+s['closed'][-10:]:
        lines.append(f"- {p['symbol']} · {'Long' if p['side']==1 else 'Short'} · {'geschlossen' if 'exit' in p else 'offen'} · {p['net']:+.3f} USDT")
    if s['calendar']:
        lines.extend(['','## Nächste erfasste Termine'])
        for v in sorted(s['calendar'].values(),key=lambda x:x['day']):
            if v['day']>s['last']:
                lines.append(f"- {datetime.fromtimestamp(v['day'],timezone.utc).date()} · {v['symbol']}")
    return '\n'.join(lines)+'\n'


def run(bot):
    root = Path('snapshot')
    source = (root/'source').read_text().strip()
    data = {}
    if source.isdigit():
        data = {k:json.loads((root/(k+'.json')).read_text()) for k in ('calendar','attention','sector','errors')}
        data['source'] = source
    state = json.loads(Path('ledger/state.json').read_text())
    result = advance(state,bot,data,int(time.time()),market)
    out = Path('result')
    out.mkdir()
    (out/'state.json').write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+'\n')
    (out/'Dashboard.md').write_text(display(result))


if __name__=='__main__':
    run(sys.argv[1].upper())
