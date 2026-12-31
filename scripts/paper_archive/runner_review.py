"""Offline review snapshots only. No workflow action, order or stop receipt."""
import argparse
import gzip
import os
from collections import defaultdict
from decimal import Decimal as D
from pathlib import Path
from statistics import median

from archive import HASH, LIMIT, ROOT, STABLE, check, create, encode, git, load, sources, utc, verify
from evidence import stats

DASH = 'paper-dashboard-data'
PREFIX = 'top100-runner-'
ARMS = {
    'paper': ('Runner', 'Vergleich für Early, Kapazitätsstudie und Rangfolge.'),
    'early': ('Early', 'Frühsignal im gepaarten Vergleich mit der Ausbruchsregel.'),
    'breadth-original': ('Breadth · original', 'Kontrolle ohne Ausschluss von USD-Bindungen und Datenquelle der Scan-Abdeckung.'),
    'breadth-no-usd-pegs': ('Breadth · noUsdPegs', 'Kontrolle für den zusätzlichen Marktbreitenfilter.'),
}
FEE = D('0.002')


def phase(event, receipt, breadth):
    """Only use contemporaneous votes recorded against the identical signal ID."""
    vote = breadth.get(event, {})
    if vote.get('reason') not in ('passed', 'no_majority'):
        return 'unknown'
    check(vote['observedAt'] < receipt['detectedAt'] and vote['end'] <= receipt['detectedAt']
          and vote['peers'] >= 20 and 0 <= vote['rising'] <= vote['peers'], 'invalid breadth observation')
    check((2 * vote['rising'] > vote['peers']) == (vote['reason'] == 'passed'), 'invalid vote')
    return vote['reason']


def reconcile(account, report, votes, *, checkpoint=False):
    opened, closed, decisions = account['positions'], account['closed'], account['decisions']
    all_trades = [*closed, *opened.values()]
    ids = {x['eventId'] for x in all_trades}
    check(len(ids) == len(all_trades) and ids == {k for k, v in decisions.items() if v['status'] == 'paper_entry'},
          'inconsistent executed signals')
    check(D(account['feeBpsPerSide']) == 20 and report['complete'] is True
          and set(report['marks']) == set(opened) and len(opened) <= 5, 'incomplete valuation')
    cash, marked, realized, buy_fees, sell_fees = D(1000), D(0), D(0), D(0), D(0)
    by_exit, by_phase = defaultdict(list), defaultdict(list)
    delays, positions, journal, no_reference, no_book = [], [], [], [], []
    for t in all_trades:
        event, entry, quote = t['eventId'], t['entryQuote'], t.get('lastExitQuote')
        # An entry-time valuation is neither a later sell quote nor an exit.
        same_book = quote is None
        if same_book:
            check(checkpoint and opened.get(t['symbol']) is t and 'lastExitQuote' not in t
                  and 'lastExitAttempt' not in t, 'no verified later quote')
            gross_at_entry = D(entry['netSaleQuote']) + D(entry['sellFeeQuote'])
            quote = dict(grossUSDT=gross_at_entry, netUSDT=entry['netSaleQuote'],
                         fullSizeBase=entry['sellBase'], at=entry['bookTimeMs'])
        decision = decisions[event]
        at, qty, cost = t['entryAt'], D(t['sellBase']), D(t['costUSDT'])
        gross, net = D(quote['grossUSDT']), D(quote['netUSDT'])
        check(entry['ordersSent'] == 0 and entry['status'] == 'observed' and entry['quote'] == 'USDT'
              and entry['instrument'] == t['symbol'] and decision['asset'] == t['asset']
              and entry['bookTimeMs'] == at and account['startedAt'] <= decision['detectedAt'] <= at
              and (at == quote['at'] if same_book else at < quote['at']) and quote['at'] <= account['asOf'], 'invalid paper fill')
        check(cost > 0 and cost + D(entry['unspentQuote']) == D(entry['budget']) == 100
              and D(entry['feeBpsAssumption']) == 20
              and D(entry['buyBase']) * FEE == D(entry['buyFeeBase'])
              and D(entry['buyBase']) - D(entry['buyFeeBase']) - D(entry['unsellableBaseDust']) == qty
              and D(entry['sellBase']) == D(quote['fullSizeBase']) == qty > 0
              and gross * (1 - FEE) == net > 0, 'quantity, fee or proceeds mismatch')
        if not decision.get('referenceClose'):
            no_reference.append(event)
        first = decision.get('firstExecutableQuote')
        if not first:
            no_book.append(event)
        else:
            check(first['at'] == at and D(first['costUSDT']) == cost, 'first book mismatch')
        cash -= cost
        line = dict(eventId=event, symbol=t['symbol'], qty=t['sellBase'], entryAt=at, costUSDT=str(cost),
                    entryAverageUSDT=str(cost / D(entry['buyBase'])), valuationAt=quote['at'],
                    exitAverageGrossUSDT=str(gross / qty), netValueUSDT=str(net), netPnlUSDT=str(net - cost))
        if t['symbol'] in opened and opened[t['symbol']]['eventId'] == event:
            mark = report['marks'][t['symbol']]
            check('exitAt' not in t and not t.get('reason')
                  and mark['source'] == ('entry_round_trip' if same_book else 'full_size_exit') and mark['reason'] is None
                  and mark['quoteAt'] == quote['at'] and D(mark['netUSDT']) == net
                  and 0 <= account['asOf'] - quote['at'] == mark['ageMs'] <= 60000
                  and t.get('lastExitAttempt', {}).get('at', -1) < quote['at'], 'missing open quote')
            positions.append(dict(line, status='offen am Prüfstichtag', quoteAgeMs=mark['ageMs']))
            marked += net
        else:
            pnl = net - cost
            check(t['reason'] in ('stop', 'timeout') and t['exitAt'] == quote['at']
                  and pnl == D(t['netPnlUSDT']), 'exit mismatch')
            key = phase(event, decision, votes)
            by_phase[key].append(float(pnl))
            by_exit[t['reason']].append(float(pnl))
            delays.append(at - decision['detectedAt'])
            journal.append(dict(line, reason=t['reason'], phase=key, delayMs=delays[-1]))
            cash += net
            realized += pnl
            buy_fees += cost * FEE
            sell_fees += gross * FEE
    equity = cash + marked
    check(len(positions) == len(opened) and len(journal) == len(closed)
          and D(account['cashUSDT']) == D(report['cashUSDT']) == cash
          and realized == D(report['realizedUSDT'])
          and equity == D(report['liquidationEquityUSDT'])
          and equity - 1000 - realized == D(report['unrealizedUSDT']), 'ledger mismatch')
    metrics = dict(stats([float(x['netPnlUSDT']) for x in journal]), decisions=len(decisions),
                   open=len(opened), netUSDT=str(equity - 1000), liquidationEquityUSDT=str(equity),
                   buyFeesAtEntryUSDT=str(buy_fees), sellFeesUSDT=str(sell_fees),
                   medianDetectionToEntryMs=median(delays) if delays else None, missingReferenceClose=no_reference,
                   missingFirstBook=no_book, historicalMissingMarks=account.get('missingValuations'),
                   closedWithQuoteGaps=sum(bool(t.get('exitQuoteFailures')) for t in closed),
                   byExit={k: stats(v) for k, v in by_exit.items()},
                   byRecordedBreadth={k: stats(v) for k, v in by_phase.items()})
    return positions, journal, metrics


def build(repo, pins, key):
    name, dependency = ARMS[key]
    files = sources(repo, pins['main'], STABLE)  # same shared Top 100 workflow and rules

    def report(suffix):
        path = PREFIX + suffix + '.json'
        raw = git(repo, 'cat-file', 'blob', pins[DASH] + ':' + path)
        check(len(raw) <= LIMIT, 'oversize paper report')
        parsed = load(raw)
        files['source/' + DASH + '/' + path + '.gz'] = gzip.compress(raw, mtime=0)
        return parsed

    breadth = report('breadth')
    check(breadth['sourceRevision'] == pins['spot-discovery'], 'wrong discovery cut')
    if key == 'paper':
        a, audit = report('paper'), report('audit')
        check(a['asOf'] == audit['asOf'] and a['sourceRevision'] == audit['sourceRevision']
              == pins['spot-discovery'], 'wrong runner cut')
        summary = audit['portfolio']
    elif key == 'early':
        a, early = report('early-state')['account'], report('early')
        check(a['asOf'] == early['asOf'] and early['latestScan']['sourceRevision'] == pins['spot-discovery']
              and early['protocol'] == 'top100-acceleration-v1', 'wrong early cut')
        summary = early['portfolio']
    else:
        arm = 'original' if key == 'breadth-original' else 'noUsdPegs'
        a, summary = breadth['accounts'][arm], breadth['summary'][arm]
        check(a['asOf'] == breadth['asOf'] and summary['closed'] == len(a['closed'])
              and summary['open'] == len(a['positions']), 'wrong breadth arm')
    positions, journal, metrics = reconcile(a, summary, breadth['breadthDecisions'])
    gaps = ['Zwischenstand im laufenden Vergleich. Kein Stopp und keine nachträgliche Glattstellung.',
            'Keine lückenlose Orderbuchhistorie. Durchschnittspreise aus den verbuchten Mengen und Beträgen.']
    for field, caption in (('missingReferenceClose', 'Einstiege ohne vorherigen Referenzschluss'),
                           ('missingFirstBook', 'Einstiege ohne gesondertes erstes Buch im Entscheidungsprotokoll'),
                           ('closedWithQuoteGaps', 'Abschlüsse mit vorübergehenden Kurslücken'),
                           ('historicalMissingMarks', 'frühere unvollständige Bewertungszeitpunkte')):
        n = metrics[field]
        if n:
            gaps.append(f'{len(n) if isinstance(n, list) else n} {caption}.')
    start, end = utc(a['startedAt']), utc(a['asOf'])
    files.update({'positions.json': encode(positions), 'trades.json': encode(journal), 'metrics.json': encode(metrics)})
    files['summary.md'] = (f'# Top 100 · {name}\n\n{start} bis {end}\n\n{dependency}\n\n'
                           f'{len(journal)} Abschlüsse mit {metrics["realizedUSDT"]:.2f} USDT realisiert. '
                           f'Mit {len(positions)} offenen Positionen {D(metrics["netUSDT"]):.2f} USDT netto.\n\n'
                           + '\n'.join('- ' + x for x in gaps) + '\n').encode()
    return files, dict(schema=1, bot=PREFIX+key, status='review_only', fromUTC=start, toUTC=end,
                       commits={k:pins[k] for k in ('main', DASH, 'spot-discovery')},
                       openPositions=len(positions), gaps=gaps)


def main():
    os.environ['GIT_NO_LAZY_FETCH'] = '1'
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path('.'))
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    pins = load((ROOT / 'pins.json').read_bytes())
    check(all(HASH.fullmatch(pins[k]) for k in ('main', DASH, 'spot-discovery')), 'unpinned source')
    for key in ARMS:
        bot = PREFIX + key
        folder = args.output / 'archive' / 'paper-bots' / bot / 'core'
        check(not any(p.is_symlink() for p in (folder, *folder.parents)), 'unsafe archive path')
        sha, _ = verify(folder, bot) if args.verify else create(folder, bot, *build(args.repo, pins, key))
        print(bot, sha)


if __name__ == '__main__':
    main()
