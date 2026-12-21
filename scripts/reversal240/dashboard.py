"""V12.72. Sample six read-only ledgers, with independent high-water marks."""
import json
import math
import os
from datetime import datetime
from pathlib import Path
import time
from zoneinfo import ZoneInfo

VIENNA = ZoneInfo("Europe/Vienna")
BAR = 900000
# Each key names one data branch after the v12- prefix.
BOTS = {
    'algo-paper': ('V12.49', 60, 1797836400000),
    'algo-120': ('V12.61', 120, 1797843600000),
    'algo-240': ('V12.67', 240, 1797845400000),
    'icp-paper': ('V12.55', 60, 1797842700000),
    'icp-120': ('V12.62', 120, 1797843600000),
    'icp-240': ('V12.68', 240, 1797845400000),
}


def local(ms):
    return datetime.fromtimestamp(ms/1000, VIENNA).strftime('%d.%m. %H:%M %Z')


def number(v):
    return type(v) in (float, int) and math.isfinite(v)


def measure(name, s, previous, now):
    version, minutes, start = BOTS[name]
    market = name.split('-')[0].upper() + '-USDT-SWAP'
    t, equity, net, n = s['observed_until'], s['equity'], s['net'], s['closed']
    if (s['market'] != market or s['version'] != version or s['start'] != start
            or s.get('minutes', 60) != minutes or s['initial'] != 1000
            or s['live'] is not False or s['mode'] != 'paper'
            or type(t) != int or t % BAR or t < start-86400000 or t > now
            or s['next'] != max(t, start) or type(n) != int or n < 0
            or not number(equity) or not number(net)):
        raise ValueError('bad identity or snapshot')
    p = s['position']
    value = 1000 + net
    if p is not None:
        if not (start <= p['at'] < t <= p['at'] + minutes*60000 and p['qty'] > 0):
            raise ValueError('position')
        value += p['qty']*(s['mark']*.9993-p['entry'])-p['entry_fee']-p['funding']
    if not math.isclose(value, equity, abs_tol=1e-8):
        raise ValueError('equity')
    if previous:
        if (t < previous['last'] or n < previous['closed']
                or (t == previous['last'] and (equity, net, n) !=
                    (previous['equity'], previous['net'], previous['closed']))):
            raise ValueError('ledger changed or moved backwards')
    peak = max(previous.get('peak', equity), equity)
    if peak <= 0:
        raise ValueError('no positive reference')
    dd = 100 * (peak-equity) / peak
    worst = max(previous.get('worst', 0), dd)
    record = dict(first=previous.get('first', t), last=t, equity=equity,
                  closed=n, net=net, peak=peak, worst=worst)
    status = 'veraltet' if now-t > 3600000 else ('Vorlauf' if t <= start else 'aktuell')
    cells = [status, local(t), f'{equity:.2f}', f'{net:+.2f}', str(n),
             'Long' if p else '–', f'{dd:.2f} %', f'{worst:.2f} %', local(record['first'])]
    return record, cells


def build(root, now):
    board = root/'board'
    board.mkdir(exist_ok=True)
    file = board/'history.json'
    history = json.loads(file.read_text()) if file.exists() else {}
    if not isinstance(history, dict) or set(history) - BOTS.keys():
        raise ValueError('unexpected history')
    lines = ['# Meridian · Reversal-Paperkonten', '',
             f'Abruf {local(now)} · Wiener Zeit · Beträge in USDT', '',
             '| Konto | Status | Daten bis | Equity | Netto | Abschlüsse | Offen | DD | Max. DD | DD seit |',
             '|---|---|---|---:|---:|---:|---|---:|---:|---|']
    for name, (version, minutes, _) in BOTS.items():
        bot = f'{name.split("-")[0].upper()} {minutes} min · {version}'
        url = f'https://github.com/Achi1984/meridian/blob/v12-{name}/state.json'
        try:
            state = json.loads((root/'ledgers'/name/'state.json').read_text())
            history[name], cells = measure(name, state, history.get(name, {}), now)
        except FileNotFoundError:
            cells = ['fehlt'] + ['–'] * 8
        except (ValueError, KeyError, TypeError, OverflowError, AttributeError):
            cells = ['ungeprüft'] + ['–'] * 8
        lines.append('| ' + ' | '.join([f'[{bot}]({url})', *cells]) + ' |')
    lines += ['', 'Netto erfasst abgeschlossene Trades nach Kosten und Funding. Equity enthält auch offene Positionen. Daten älter als 60 Minuten sind als veraltet markiert.',
              '', 'Drawdown (DD) misst den Rückgang vom bisherigen Equity-Hoch je Konto ab der ersten gespeicherten Stichprobe. Bewegungen zwischen den Abrufen bleiben unsichtbar. Konten mit unterschiedlichem Start oder Datenstand nur über gemeinsame Zeiträume vergleichen.', '']
    report = '\n'.join(lines)
    file.write_text(json.dumps(history, indent=2, sort_keys=True, allow_nan=False)+'\n')
    (board/'Dashboard.md').write_text(report)
    return report


if __name__ == '__main__':
    page = build(Path('.'), int(time.time()*1000))
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as summary:
            summary.write(page)
    print(page)
