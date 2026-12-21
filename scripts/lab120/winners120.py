"""Research gate only. No account, execution or deployment interface."""
import csv
from dataclasses import dataclass
from datetime import date, timedelta
from hashlib import sha256
from itertools import product
import json
from math import fsum, isfinite, sqrt
from pathlib import Path
from statistics import NormalDist
import sys

INITIAL = 1000.
DAYS = [(date(2024, 12, 1) + timedelta(days=k)).isoformat() for k in range(730)]
GRID = {f'{side}_{risk}_w{w}_f{f}_b{b}' for side, risk, w, f, b in
        product(('short','long'), ('fixed','adaptive'), range(2), range(2), range(2))}


def hac_t(xs, lag=7):
    """Newey-West mean t statistic with Bartlett weights on daily data."""
    n = len(xs)
    if n <= lag or not all(isfinite(x) for x in xs):
        return None
    mu = fsum(xs)/n
    x = [v-mu for v in xs]
    variance = fsum(z*z for z in x)
    for k in range(1, lag+1):
        variance += 2*(1-k/(lag+1))*fsum(a*b for a,b in zip(x,x[k:]))
    return mu*n/sqrt(variance) if variance > 1e-20 else None


def drawdown(values):
    top, dd = values[0], 0.
    for value in values:
        top = max(top, value)
        dd = max(dd, 1-value/top)
    return 100*dd


@dataclass(frozen=True)
class Evidence:
    """Trusted caller must verify evidence for this exact version and evaluation."""
    complete_costs: bool = False
    unseen: bool = False
    trial_registry_complete: bool = False
    independent_review_pass: bool = False
    forward_days: int = 0
    forward_net: float = 0.
    risk_checks_pass: bool = False


def assess(variant, equity, benchmark, trials, proof=Evidence()):
    """Aligned EOD paths include day-zero capital. Apply to untouched data only for selection."""
    if (len(equity) != len(benchmark) or len(equity) < 91 or equity[0] != benchmark[0]
            or type(trials) is not int or trials < 1
            or not all(isfinite(x) and x > 0 for path in (equity, benchmark) for x in path)):
        raise ValueError('incomplete or invalid panel')
    # One-sided family error anchored at t=3 for one prespecified test.
    normal = NormalDist()
    threshold = -normal.inv_cdf(normal.cdf(-3)/trials)
    a, b = ([y/x-1 for x,y in zip(path,path[1:])] for path in (equity, benchmark))
    t = hac_t(a)
    alpha_t = hac_t([x-y for x,y in zip(a,b)])
    dd, ref_dd = map(drawdown, (equity, benchmark))
    checks = {
        'cash_t': t is not None and t > threshold,
        'excess_t': alpha_t is not None and alpha_t > threshold,
        'net': equity[-1] > max(benchmark[-1], equity[0]),
        'drawdown': dd < ref_dd,
        'cost_data': proof.complete_costs is True,
        'unseen': proof.unseen is True,
        'registry': proof.trial_registry_complete is True,
        'verifier': proof.independent_review_pass is True,
        'forward': type(proof.forward_days) is int and proof.forward_days >= 28
                   and isfinite(proof.forward_net) and proof.forward_net > 0,
        'risk': proof.risk_checks_pass is True,
    }
    failed = [k for k, ok in checks.items() if not ok]
    return dict(variant=variant, days=len(a), trials=trials, net=equity[-1]-equity[0],
                benchmark_net=benchmark[-1]-benchmark[0], dd_pct=dd, benchmark_dd_pct=ref_dd,
                t=t, excess_t=alpha_t, threshold=threshold, verdict='reject' if failed else 'pass',
                failed=' '.join(failed))


def benchmark(folder):
    """Passive equal-weight young perpetual basket, reconstituted monthly."""
    from report114 import groups, ROOT, START, MONTHS, LAST, BAR
    from replay108 import FEE
    caps = json.loads((ROOT/'cap50.json').read_text())
    markets = json.loads((folder/'manifest.json').read_text())['markets']
    # Store only relevant monthly slices, reading each market once.
    periods = {}
    for i,j in zip(MONTHS,MONTHS[1:]+[LAST]):
        t = START+i*BAR
        coins = groups(caps[str(t)]['members'], [], t)['young']
        periods[i,j] = sorted(coins.intersection(markets))
    held = {period:{} for period in periods}
    for coin in sorted(set().union(*periods.values())):
        raw = (folder/(coin+'.json')).read_bytes()
        if sha256(raw).hexdigest() != markets[coin]['sha256']:
            raise ValueError('bad history '+coin)
        item = json.loads(raw)
        rates = {int(t):r for t,r in item['rates'].items()}
        gaps = set(item['gaps'])
        for (i,j),coins in periods.items():
            if coin not in coins or not item['bars'][i]:
                continue
            bars = item['bars'][i:j]
            if any(not x or x['time'] != START+(i+k)*BAR for k,x in enumerate(bars)):
                raise ValueError('benchmark candle gap '+coin)
            held[i,j][coin] = bars, rates, gaps

    balance, rows, missing = INITIAL, [], 0
    for (i,j),basket in held.items():
        amount = balance*min(.20, .60/max(1,len(basket)))
        qty = {c:amount/bars[0]['open'] for c,(bars,_,_) in basket.items()}
        cash = balance-len(basket)*amount*(1+FEE)
        for k in range(j-i):
            value = 0.
            for c,(bars,rates,gaps) in basket.items():
                bar = bars[k]
                t = bar['time']
                if k:
                    missing += int(t in gaps)
                    cash -= qty[c]*bar['open']*rates.get(t,0.)
                value += qty[c]*bar['close']
            if (k+1)%96 == 0:
                balance = cash+value*(1-FEE)
                rows.append(dict(date=DAYS[len(rows)],equity=balance,
                                 basket=' '.join(basket),funding_gaps=missing))
    if len(rows) != len(DAYS):
        raise ValueError('benchmark calendar')
    return rows


def read_paths(out):
    paths = {v:{} for v in GRID}
    with (out/'daily.csv').open(newline='') as f:
        for r in csv.DictReader(f):
            v, d = r['variant'],r['date']
            if v not in GRID or d in paths[v]:
                raise ValueError('unknown variant or duplicate day')
            paths[v][d] = float(r['equity'])
    with (out/'summary.csv').open(newline='') as f:
        records = list(csv.DictReader(f))
    if len(records) != len(GRID) or {r['variant'] for r in records} != GRID:
        raise ValueError('incomplete grid')
    for r in records:
        v = r['variant']
        if sorted(paths[v]) != DAYS:
            raise ValueError('bad calendar '+v)
        net = paths[v][DAYS[-1]]-INITIAL
        ledger = float(r['gross'])-float(r['cost'])-float(r['funding'])
        if not (abs(net-float(r['net'])) < 1e-6 and abs(net-ledger) < 1e-6):
            raise ValueError('net reconciliation '+v)
    return {v:[INITIAL]+[p[d] for d in DAYS] for v,p in paths.items()}


def run(folder, out):
    from cause114 import write
    paths = read_paths(out)
    ref = benchmark(folder)
    write(out/'benchmark.csv', ref)
    base = [INITIAL]+[r['equity'] for r in ref]
    # The entire history was already evaluated in V12.114. No portion qualifies as unseen.
    rows = [assess(v,paths[v],base,len(paths)) for v in sorted(paths)]
    write(out/'verdicts.csv',rows)
    passed = [r for r in rows if r['verdict']=='pass']
    with (out/'winners.csv').open('w',newline='') as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        w.writeheader()
        w.writerows(sorted(passed,key=lambda r:-r['excess_t']))
    lines = ['# V12.120 · Zentraler Winners Filter','',
        f"{len(passed)} von {len(rows)} Varianten bestehen. [Einzelurteile](verdicts.csv) · [Bestanden](winners.csv) · [Referenz](benchmark.csv)",'',
        f"Passiver Long-Korb nach Kosten {base[-1]-INITIAL:+.2f} USDT, maximaler Rückgang {drawdown(base):.2f} %. "
        "Monatlicher Kauf der am Monatsanfang verfügbaren jungen Top-50-Perpetuals, Verkauf zum letzten Schluss. "
        "Gleichgewichtet mit höchstens 20 % pro Coin und 60 % insgesamt bei Einstieg. Der Rest bleibt in USDT. "
        "Das ist ein monatlich erneuerter Haltevergleich, kein statischer Spot-Index. "
        f"0,07 % je Seite und historisches Funding, bei {ref[-1]['funding_gaps']} fehlenden Zahlungen nur diagnostisch mit null gerechnet.",'',
        "Beide Pfade starten mit 1.000 USDT. Tagesendwerte in UTC enthalten Ausstiegskosten. "
        "Der tägliche maximale Rückgang weicht von der Messung alle 15 Minuten in summary.csv ab.",'',
        "1. Beide t-Werte für Tagesrendite gegen Cash und Differenz zur Referenz müssen die Schwelle übertreffen. "
        f"Newey-West mit sieben Verzögerungen und einseitiger Bonferroni-Korrektur ab t > 3 ergibt für {len(rows)} Versuche {rows[0]['threshold']:.4f}. "
        "Die Normalapproximation ist diagnostisch. Frühere Versuche erhöhen die erforderliche Hürde zusätzlich. Leere t-Werte bedeuten zu wenig Streuung.",
        "2. Nettoergebnis positiv und höher als beim passiven Korb.",
        "3. Kleinerer maximaler Rückgang als beim Korb.",
        "4. Unabhängige erfolgreiche Prüfung dieser Version und bestätigte Risikoprüfung. Zusätzlich müssen vollständige Kosten, das gesamte Versuchsregister, mindestens 90 unberührte Tage und mindestens 28 Vorwärtstesttage mit positivem Gesamtergebnis belegt sein.",'',
        "Der 24-Monats-Zeitraum wurde bereits ausgewertet. Das Skript vergibt dafür keine Freigabe und nimmt keine Prüfnachweise aus Ergebnisdateien entgegen. "
        "Ein neuer Prüfzeitraum erfordert separat verifizierte Nachweise je Version. Keine Verbindung zu laufenden Konten.",'',
        '| Ablehnungsgrund | Anzahl |','|---|---:|']
    for code in ('cash_t','excess_t','net','drawdown','cost_data','unseen','registry','verifier','forward','risk'):
        lines.append(f"| {code} | {sum(code in r['failed'].split() for r in rows)} |")
    (out/'WINNERS.md').write_text('\n'.join(lines)+'\n')


if __name__ == '__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]))
