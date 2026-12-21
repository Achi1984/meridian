"""Research only. The previous artifact is the sole local state."""
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import json
import time

from sources import chain, stream, llama, cliffs
from study import DAY, GROUPS, MARKETS, midnight, prices, rates, sectors, evaluate, controls

OUT = Path('out')
INPUT = Path('input')
SOCIAL = 'BTC ETH SOL XRP DOGE ADA LINK AVAX SUI APT ARB OP JUP ONDO WLD STRK PEPE TAO UNI ENA'.split()


def save(name, value):
    (OUT/name).write_text(json.dumps(value,sort_keys=True,allow_nan=False))


def daystr(t):
    return datetime.fromtimestamp(t,timezone.utc).date().isoformat()


def schedule(base, data, now):
    calendar = []
    for r in base:
        if (r['kind']=='scheduled_unlock' and not r['feed_failed']
                and midnight(r['day'])>=now//DAY*DAY):
            calendar.append(dict(token=r['token'],day=r['day'],amount=r['amount'],
                                 source='TokenUnlocks',symbol=r['symbol']))
    for project in data:
        if not project.get('gecko_id'):
            continue
        for stamp,amount in cliffs(project.get('upcomingEvent')):
            if stamp >= now:
                calendar.append(dict(token=project['gecko_id'],day=daystr(stamp),
                    source='DefiLlama',symbol=project.get('tSymbol'),amount=amount,
                    timestamp=stamp,slug=project.get('protocolSlug')))
    return calendar


def pin(state, calendar, observed):
    # Freeze membership at first capture in [D-8, D-7). Never remove it later.
    for row in calendar:
        day = midnight(row['day'])
        token = row['token']
        if token in MARKETS and 7*DAY < day-observed <= 8*DAY:
            key = token+':'+row['day']
            state.setdefault(key,dict(observed=observed,**row))


def run():
    OUT.mkdir(exist_ok=True)
    prior = Path('previous/state.json')
    state = json.loads(prior.read_text()) if prior.exists() else dict(history={},pins={},chain=[])
    now = int(time.time())
    today = now//DAY*DAY
    errors = {}
    if (INPUT/'reset').exists():
        errors['history'] = 'archive expired; new series'
    state.setdefault('started',now)
    report = ['# Meridian Research · '+daystr(now)+' UTC','']
    def attempt(label, func, *args):
        try:
            return func(*args)
        except Exception as exc:
            errors[label] = type(exc).__name__+' '+str(exc)[:150]
            return None

    base = list(map(json.loads,(INPUT/'events.jsonl').read_text().splitlines()))
    checks = json.loads((INPUT/'status.json').read_text())
    for feed in ('calendar','changes'):
        check = checks[feed]
        if 'error' in check or not 0 <= now-check['observed'] < 8*3600:
            errors[feed] = 'MR01 incomplete or stale'
            base = [r for r in base if r['feed']!=feed]
    index = attempt('llama',llama) or {}
    if not 0 <= time.time()-index.get('generatedAtSec',0) < 2*DAY:
        errors['llama'] = 'missing or stale'
        index = {}
    projects = index.get('data',[])
    calendar = schedule(base,projects,now)
    seen = int(time.time())
    pin(state['pins'],calendar,seen)
    save('calendar.json',dict(observed=seen,archive_run=(INPUT/'run').read_text().strip(),
                              events=calendar))
    report.extend(['## MR03.1 · Kalender',
        f"{len(set(x['token'] for x in calendar))} Token-IDs · {len(set((x['token'],x['day']) for x in calendar))} Token-Tage · {len(state['pins'])} vorgemerkte Termine",
        'Quellen: [TokenUnlocks](https://tokenunlocks.org/api/) und [DefiLlama](https://defillama.com/unlocks). Abweichende Mengen bleiben getrennt.',''])

    current = {}
    for symbol in SOCIAL:
        history = state['history'].setdefault(symbol,[])
        tick = attempt('social/'+symbol,stream,symbol,now,history)
        if tick:
            current[symbol] = tick
            history.append(tick)
        state['history'][symbol] = [t for t in history if t['time']>=now-7*DAY]
        time.sleep(.25)
    save('attention.json',current)
    report.extend(['## MR04 · Stocktwits',
        f"{len(current)}/{len(SOCIAL)} Streams · {sum(v['censored'] for v in current.values())} am Seitenlimit · {sum(v['baseline'] is not None for v in current.values())} mit Vergleichswert",
        'Spitzen: '+(', '.join(s for s,v in current.items() if v['spike']) or 'keine markiert'),
        'Autoren in 60 Minuten, maximal 30 Beiträge pro Stream.',''])
    wallet = attempt('wallet',chain,state['chain'][-1]['end'] if state['chain'] else 0)
    report.append('## MR05 · Binance 14 auf Ethereum')
    if wallet:
        state['chain'] = (state['chain']+[wallet])[-168:]
        report.append(f"Blöcke {wallet['start']}–{wallet['end']} · Lücke {wallet['missing']} · {len(wallet['logs'])} Transfers · {wallet['large']} ab 100.000 Einheiten")
        for asset in ('USDT','USDC'):
            inbound = wallet['totals'].get(asset+'_in',0)
            outbound = wallet['totals'].get(asset+'_out',0)
            report.append(f"- {asset} · Eingang {inbound:.2f} · Ausgang {outbound:.2f} · Saldo {inbound-outbound:+.2f}")
    else:
        report.append('Keine aktuelle Messung')
    report.append('')
    save('state.json',state)

    samples = {k:defaultdict(set) for k in ('cliff','supply','forward')}
    for r in base:
        if (r['kind']=='reported_supply_change' and not r['feed_failed'] and
                r['token'] in MARKETS and (r['pct_change'] or 0)>=1):
            samples['supply'][r['token']].add(midnight(r['day']))
    for r in state['pins'].values():
        samples['forward'][r['token']].add(midnight(r['day']))
    mapping = {p['gecko_id']:p['protocolSlug'] for p in projects if p.get('protocolSlug') and p.get('gecko_id') in MARKETS}
    for token, slug in mapping.items():
        def historic():
            page = llama(slug)
            record = page['emissions']
            if record['geckoId'] != token or page['tokenSymbol'].upper()!=MARKETS[token]:
                raise ValueError('different asset')
            return cliffs(record['events'])
        events = attempt('schedule/'+token,historic)
        if events:
            samples['cliff'][token].update(t//DAY*DAY for t,_ in events if t<today)
        time.sleep(.35)
    save('samples.json',dict(mapping=mapping,days={k:{t:sorted(d) for t,d in v.items()}
                                                  for k,v in samples.items()}))
    needed = {MARKETS[k] for sample in samples.values() for k,days in sample.items()
              if any(today-60*DAY<=d<=today-9*DAY for d in days)}
    market = {}
    for sym in sorted(needed.union({'BTC'},*GROUPS.values())):
        p = attempt('price/'+sym,prices,sym)
        if p:
            market[sym] = dict(price=p)
            if sym in needed or sym=='BTC':
                f = attempt('funding/'+sym,rates,sym,today)
                if f:
                    market[sym]['rates'] = f
        time.sleep(.23)
    save('market.json',market)
    results, missing = evaluate(samples,market,today)
    matched = controls(results,market)
    save('controls.json',matched)
    save('comparison.json',dict(asof=today,results=results,missing=missing))
    report.extend(['## MR03.2 · Netto je 100 USDT, Mittelwert',
        'Rückblick und vorab erfasste Termine getrennt. Annahme je Seite 5 bp Gebühren und 3 bp Slippage, Stress doppelt. Funding auf 100 USDT. Keine Kontorendite.',
        '| Gruppe | Fenster | n | Long | Short | Long Stress | Short Stress |',
        '|---|---|---:|---:|---:|---:|---:|'])
    for sample in samples:
        for period in ('before','after'):
            parts = [x[period] for x in results if x['sample']==sample]
            values = [f'{sum(x[k] for x in parts)/len(parts):+.3f}' if parts else '–'
                      for k in ('long','short','long_stress','short_stress')]
            report.append('| '+' | '.join([sample,period,str(len(parts))]+values)+' |')
    for sample,windows in matched.items():
        for period,values in windows.items():
            report.append(f"- {sample} {period} · Short minus BTC-Short {values['excess_mean']:+.3f} USDT · besser bei {values['beat_btc']}/{values['n']}")
    report.extend([f'Unvollständige Paare: {len(missing)}','', '## MR06 · Sektoren'])
    report.append('Vergleich bis '+daystr(today-DAY)+' 00:00 UTC')
    bar = INPUT/'barometer.json'
    context = attempt('market126',json.loads,bar.read_text()) if bar.exists() else None
    if context and 0<=time.time()-context['fetched']/1000<=30*3600:
        report.append(f"V12.126 {context['phase']} · {context['score']} / 100")
    else:
        context = None
        report.append('V12.126 fehlt oder veraltet')
    groups = attempt('sectors',sectors,market,today) or []
    save('sector.json',dict(groups=groups,context=context,asof=today-DAY))
    for g in groups:
        report.append(f"- {g['name']} · 7 Tage vs. BTC {g['vs_btc_7d']:+.2f} Prozentpunkte · {g['positive']}/{len(g['members'])} positiv")
    report.append(f'\nDatenlücken: {len(errors)} (errors.json)')
    save('errors.json',errors)
    (OUT/'report.md').write_text('\n'.join(report)+'\n')
    print('MR',len(calendar),len(current),len(results),len(groups),list(errors))
    if not any((current,calendar,results,groups,wallet)):
        raise RuntimeError('no data')


if __name__ == '__main__':
    run()
