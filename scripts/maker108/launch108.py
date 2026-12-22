"""Public data only. Keep the isolated paper state and an auditable depth sample."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import json
from engine108 import advance
from feed108 import OKX

BAR = 900_000
COINS = json.loads(Path(__file__).with_name('top50.json').read_text())


def observe(state, feed):
    end = (feed.now() - 30000) // BAR * BAR
    if end < state.get('observed_until', 0):
        raise ValueError('regressive cutoff')
    instruments = feed.instruments()
    symbols = [c for c in COINS if c in instruments]
    if len(set(symbols)) < 25:
        raise ValueError('insufficient coverage')
    required = set(state['positions']) | set(state['pending'])
    if required - set(symbols):
        raise ValueError('held instrument absent')

    def read(coin):
        try:
            if coin in required and end-state['observed_until'] > 97*BAR:
                count = (end-state['observed_until'])//BAR
                if count > 288:
                    raise ValueError('manual reconciliation needed')
                return coin, feed.bars(coin, end, count)
            return coin, feed.bars(coin, end)
        except (ValueError, OSError):
            if coin in required:
                raise
            return coin, None

    with ThreadPoolExecutor(4) as pool:
        bars = {c: b for c, b in pool.map(read, symbols) if b}
    if len(bars) < max(25, .90*len(symbols)):
        raise ValueError('incomplete panel')
    sample = {}
    for coin in ('ETH', 'SOL', 'LTC'):
        if coin in bars:
            try:
                ob = feed.book(coin)
                sample[coin] = dict(time=ob['time'], T=ob['T'], seqId=ob.get('seqId'), bids=ob['bids'][:10], asks=ob['asks'][:10])
            except (ValueError, OSError):
                continue
    if not sample and not required:
        raise ValueError('no observable book')
    updated, events = advance(state, end, bars, feed)
    updated['coverage'] = dict(available=list(bars), unavailable=sorted(set(COINS)-set(symbols)),
                               incomplete=sorted(set(symbols)-set(bars)))
    return updated, events, sample


def board(s, sample):
    t = datetime.fromtimestamp(s['observed_until']/1000,timezone.utc)
    coverage = s['coverage']
    lines = ['# V12.103 · Maker-Portfolio auf OKX', '',
             f"Kerzenschluss {t:%d.%m.%Y %H:%M} UTC · {len(coverage['available'])}/50 Märkte · nur Paper",
             '', '| Start USDT | Equity USDT | Netto USDT | Offen | Maker wartet | Abschlüsse |',
             '|---:|---:|---:|---:|---:|---:|',
             f"| 5000 | {s['equity']:.2f} | {s['equity']-5000:+.2f} | {len(s['positions'])} | {len(s['pending'])} | {s['closed']} |",
             '', f"Kosten bisher {s['cost']:.2f} USDT · Funding gezahlt {s['funding']:+.2f} USDT · Max. Rückgang {s['max_dd']:.2f} % · Netto bei doppelten Handelskosten {s['equity_stress']-5000:+.2f} USDT",
             '', f"Aufträge {s['orders']} · Ausführungen {s['fills']} · davon teilweise {s['partials']} · verfallen {s['expired']} · blockiert {s['blocked']} · verpasste Zeitfenster {s['missed']}",
             '', '## Kontrollmessung am Orderbuch', '',
             '| Markt | Geld | Brief | Spread in Basispunkten |', '|---|---:|---:|---:|']
    for coin, ob in sample.items():
        bid, ask = ob['bids'][0][0], ob['asks'][0][0]
        lines.append(f'| {coin} | {bid} | {ask} | {20000*(ask-bid)/(ask+bid):.2f} |')
    lines += ['', 'Ohne Daten oder passenden Kontrakt · '+', '.join(coverage['unavailable']+coverage['incomplete']),
              '', 'Diese Stichproben sind keine Ausführungen. Die Simulation prüft bei jedem Einstieg ein eigenes Orderbuch.',
              '', '[Konto](state.json) · [Markttiefe](depth.json) · [Ablauf](https://github.com/Achi1984/meridian/actions/workflows/maker108.yml)']
    return '\n'.join(lines)+'\n'


if __name__ == '__main__':
    state = json.loads(Path('ledger/state.json').read_text())
    updated, events, sample = observe(state, OKX())
    out = Path('result')
    out.mkdir()
    for key, value in [('state', updated), ('events',events), ('depth',sample)]:
        (out/(key+'.json')).write_text(json.dumps(value, sort_keys=True, allow_nan=False)+'\n')
    report = board(updated,sample)
    (out/'Dashboard.md').write_text(report)
    print(report)
