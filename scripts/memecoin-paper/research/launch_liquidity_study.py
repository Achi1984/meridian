"""One prospective matched Solana cohort. Only public discovery and indicative quotes."""
from collections import Counter
import json
from pathlib import Path
import time

from buyer_evidence import buyer_evidence
from liquidity_accounts import Book
from new_pool_watch import SIZE, USDC, WSOL, get, quote as raydium_quote, spot_quote
from newcomer_research import ERRORS
from newcomer_wave_pair import provider_error_fields, scan

NO_ROUTE = {'NO_ROUTES_FOUND', 'COULD_NOT_FIND_ANY_ROUTE', 'TOKEN_NOT_TRADABLE'}


def run(report, log, *, discover=scan, buyers=buyer_evidence, read=get,
        quote=spot_quote, alternate=raydium_quote, now=time.time, sleep=time.sleep):
    book = Book()
    watch, selected, sizes = {}, {}, {}
    counts = Counter()

    def event(kind, **fields):
        print(json.dumps(dict(event=kind, at=now(), **fields)), file=log, flush=True)

    def record(events):
        for item in events:
            print(json.dumps(item), file=log, flush=True)

    def save():
        result = dict(mode='paper', unit='USDC', quoteProvider=provider,
                      selected=len(selected), evidence=dict(counts), accounts=book.summary())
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
                bands.add(band)
        if selected or attempt == 2:
            break
        sleep(60)
    if not successful_scans:
        counts['discoveryUnavailable'] += 1
        save()
        raise RuntimeError('No successful discovery response')

    for mint, row in selected.items():
        evidence = buyers(row, read, now())
        counts[evidence['status']] += 1
        event('buyerEvidence', mint=mint, pool=row['pool'], created=row['created'], **evidence)
        try:
            qty = quote(USDC, mint, SIZE)
            bid = quote(mint, USDC, qty)
        except ERRORS as exc:
            counts['entryQuoteUnavailable'] += 1
            event('entryQuoteUnavailable', mint=mint, **provider_error_fields(exc))
            continue
        record(book.enter(mint, qty, bid, evidence['status'], now()))
        sizes[mint] = qty

    while any(book.active(mint) for mint in sizes):
        sleep(60)
        for mint, qty in sizes.items():
            if not book.active(mint):
                continue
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
            record(book.observe(mint, bid, received, no_route=no_route))
    save()


if __name__ == '__main__':
    with open('liquidity-study.jsonl', 'w') as stream:
        run('liquidity-summary.json', stream)
