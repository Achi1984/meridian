"""One prospective matched Solana cohort. Only public discovery and indicative quotes."""
from collections import Counter
import json
from pathlib import Path
import time

from buyer_evidence import WINDOW, BuyerFeed, BuyerWindow, timestamp
from liquidity_accounts import Book
from meme_paper_account import FEE, UNIT
from new_pool_watch import SIZE, USDC, WSOL, get, quote as raydium_quote, spot_quote
from newcomer_research import ERRORS
from newcomer_wave_pair import provider_error_fields, scan

OBSERVATION_SECONDS = 600
EXTRA_CAPTURE_OFFSETS = (20, 40)
MAX_EXTRA_CAPTURES_PER_POOL = 10
NO_ROUTE = {'NO_ROUTES_FOUND', 'COULD_NOT_FIND_ANY_ROUTE', 'TOKEN_NOT_TRADABLE'}


def run(report, log, *, discover=scan, buyers=None, read=get,
        quote=spot_quote, alternate=raydium_quote, now=time.time, sleep=time.sleep):
    book = Book()
    delayed = Book(('baseline', 'buyer'))
    watch, selected, pending = {}, {}, {}
    windows = {}
    feed = BuyerFeed(read, now)
    extra_attempts = Counter()
    positions = []
    paths = {}
    delayed_counts = Counter()
    timing = Counter()
    counts = Counter()

    def event(kind, **fields):
        print(json.dumps(dict(event=kind, at=now(), **fields)), file=log, flush=True)

    def record(events):
        for item in events:
            print(json.dumps(item), file=log, flush=True)

    def save():
        result = dict(mode='paper', unit='USDC', quoteProvider=provider,
                      selected=len(selected), evidence=dict(counts), accounts=book.summary(),
                      candidatePaths=paths,
                      afterFiveMinutes=dict(evidence=dict(delayed_counts), timing=dict(timing),
                                            accounts=delayed.summary()))
        Path(report).write_text(json.dumps(result, indent=2)+'\n')

    provider = 'Jupiter'
    # Select one quote venue before discovery. Never mix venues within a cohort.
    try:
        quote(USDC, WSOL, SIZE)
    except ERRORS as exc:
        event('providerProbeFailed', provider=provider, **provider_error_fields(exc))
        provider, quote = 'Raydium', alternate
        try:
            quote(USDC, WSOL, SIZE)
        except ERRORS as exc:
            event('providerProbeFailed', provider=provider, **provider_error_fields(exc))
            counts['quoteProviderUnavailable'] += 1
            save()
            raise

    successful_scans = 0
    for attempt in range(3):
        try:
            candidates = discover(watch)
            successful_scans += 1
        except ERRORS as exc:
            event('discoveryUnavailable', **provider_error_fields(exc))
            candidates = []
        bands = set()
        for row in candidates:
            band = 'strong' if row['buys'] >= 3*row['sells'] else 'moderate'
            if band not in bands and row['mint'] not in selected:
                selected[row['mint']] = row
                paths[row['mint']] = dict(firstSelectedAt=now(), pool=row['pool'],
                                          buyerStatus=None, observedQuotes=0, bestNetUsdc=None)
                bands.add(band)
        if selected or attempt == 2:
            break
        sleep(60)
    if not successful_scans:
        counts['discoveryUnavailable'] += 1
        save()
        raise RuntimeError('No successful discovery response')

    def assess(mint, row, observed, deadline=None):
        if buyers is not None:
            return buyers(row, read, observed)
        if mint not in windows:
            windows[mint] = BuyerWindow()
        def fetch(url, max_age):
            return feed.fetch(url, max_age, deadline)
        return windows[mint].observe(row, fetch, observed)

    def entry(mint, row, books):
        observed = now()
        evidence = assess(mint, row, observed)
        phases = [phase for phase, _ in books]
        discovery = 'discovery' in phases
        path = paths[mint]
        if discovery:
            path['buyerStatus'] = evidence['status']
        for phase in phases:
            counter = counts if phase == 'discovery' else delayed_counts
            counter[evidence['status']] += 1
        event('buyerEvidence', mint=mint, pool=row['pool'], created=row['created'],
              phases=phases, assessedAt=observed, **evidence)
        try:
            qty = quote(USDC, mint, SIZE)
            bid = quote(mint, USDC, qty)
        except ERRORS as exc:
            if discovery:
                path['entryQuoteUnavailable'] = True
            for phase in phases:
                counter = counts if phase == 'discovery' else delayed_counts
                counter['entryQuoteUnavailable'] += 1
            event('entryQuoteUnavailable', mint=mint, phases=phases, **provider_error_fields(exc))
            return
        received = now()
        for phase, ledger in books:
            events = ledger.enter(mint, qty, bid, evidence['status'], received)
            record(dict(item, phase=phase) for item in events)
            if phase == 'discovery':
                path['arms'] = {e['arm']: e.get('reason', e['event']) for e in events}
                path.update(entryQuoteAt=received, qty=qty)
                if qty > 0 and bid > 0:
                    path.update(observedQuotes=1, bestNetUsdc=(bid-SIZE-2*FEE)/UNIT,
                                bestAt=received, lastQuoteAt=received)
            if ledger.active(mint) or (phase == 'discovery' and path['observedQuotes']):
                positions.append((phase, ledger, mint, qty))

    for mint, row in selected.items():
        books = [('discovery', book)]
        try:
            due = timestamp(row['created']) + WINDOW
        except (ValueError, TypeError, AttributeError, OverflowError):
            event('delayedEntryUnavailable', mint=mint, reason='invalidCreationTime')
            delayed_counts['invalidCreationTime'] += 1
        else:
            if now() >= due:
                timing['alreadyMature'] += 1
                books.append(('afterFiveMinutes', delayed))
            else:
                timing['deferred'] += 1
                pending[mint] = due
        entry(mint, row, books)

    def watching(phase, mint, at):
        path = paths[mint]
        return (phase == 'discovery' and path['observedQuotes'] > 0
                and at <= path['entryQuoteAt'] + OBSERVATION_SECONDS)

    def wait_for_quote():
        if not pending or buyers is not None:
            sleep(60)
            return
        start = now()
        for offset in EXTRA_CAPTURE_OFFSETS:
            slot = start + offset
            if now() >= slot + 8:
                continue
            sleep(max(0, slot-now()))
            mints = list(pending)
            if offset == EXTRA_CAPTURE_OFFSETS[-1]:
                mints.reverse()
            for mint in mints:
                maturity = pending[mint]
                observed = now()
                if (observed >= maturity or observed >= slot + 8
                        or extra_attempts[mint] >= MAX_EXTRA_CAPTURES_PER_POOL):
                    continue
                extra_attempts[mint] += 1
                evidence = assess(mint, selected[mint], observed, deadline=slot+8)
                event('buyerSnapshot', mint=mint, pool=selected[mint]['pool'],
                      cadence='intraMinute', assessedAt=observed, **evidence)
        sleep(max(0, start+60-now()))

    while pending or any(ledger.active(mint) or (phase == 'discovery' and
                         now() < paths[mint]['entryQuoteAt'] + OBSERVATION_SECONDS)
                         for phase, ledger, mint, _ in positions):
        wait_for_quote()
        observations = {}
        for phase, ledger, mint, qty in positions:
            if not ledger.active(mint) and not watching(phase, mint, now()):
                continue
            key = mint, qty
            if key not in observations:
                no_route = False
                try:
                    bid = quote(mint, USDC, qty)
                except ERRORS as exc:
                    bid = None
                    error = provider_error_fields(exc)
                    no_route = error.get('providerErrorCode') in NO_ROUTE
                    event('quoteUnavailable', mint=mint, qty=qty, **error)
                received = now()
                event('resaleObservation', mint=mint, qty=qty, bidRaw=bid, receivedAt=received)
                observations[key] = bid, received, no_route
            bid, received, no_route = observations[key]
            if bid is not None and watching(phase, mint, received):
                path = paths[mint]
                net = (bid-SIZE-2*FEE)/UNIT
                path['observedQuotes'] += 1
                path['lastQuoteAt'] = received
                if net > path['bestNetUsdc']:
                    path.update(bestNetUsdc=net, bestAt=received)
            record(dict(item, phase=phase) for item in
                   ledger.observe(mint, bid, received, no_route=no_route))
        for mint, due in list(pending.items()):
            if now() >= due:
                del pending[mint]
                entry(mint, selected[mint], [('afterFiveMinutes', delayed)])
            elif buyers is None:
                observed = now()
                evidence = assess(mint, selected[mint], observed)
                event('buyerSnapshot', mint=mint, pool=selected[mint]['pool'],
                      assessedAt=observed, **evidence)
    save()


if __name__ == '__main__':
    with open('liquidity-study.jsonl', 'w') as stream:
        run('liquidity-summary.json', stream)
