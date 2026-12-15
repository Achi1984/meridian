"""Measure net accumulation by transaction sender in a pool's first five minutes."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from email.utils import parsedate_to_datetime
from datetime import datetime
from decimal import Decimal, DecimalException
from http.client import HTTPException
from math import isfinite
from urllib.error import HTTPError
import re

TRADES_ORIGIN = 'https://api.geckoterminal.com/api/v2/networks/solana'
WALLET = re.compile(r'[1-9A-HJ-NP-Za-km-z]{32,44}')
WINDOW = 300
PAGE_CAP = 300
MIN_NET_BUYERS = 4
MAX_BUYER_SHARE = Decimal('0.40')


def timestamp(value):
    dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if dt.tzinfo is None:
        raise ValueError('timestamp without timezone')
    return dt.timestamp()


class CaptureUnavailable(OSError):
    def __init__(self, reason, retry_at=None):
        super().__init__(reason)
        self.reason = reason
        self.retry_at = retry_at


class BuyerFeed:
    """One public feed per cohort, with shared rate-limit and optional-read budgets."""
    def __init__(self, read, clock):
        self.read = read
        self.clock = clock
        self.retry_at = 0
        self.inflight = None

    def _read(self, url, max_age):
        try:
            return self.read(url, max_age)
        except HTTPError as exc:
            if exc.code != 429:
                raise
            received = self.clock()
            raw = (exc.headers or {}).get('Retry-After', '')
            try:
                until = (received + int(raw) if raw.isdigit()
                         else parsedate_to_datetime(raw).timestamp())
            except (TypeError, ValueError, OverflowError):
                until = received + 60
            self.retry_at = max(received + 1, until)
            raise CaptureUnavailable('rateLimited', self.retry_at) from exc

    def fetch(self, url, max_age, deadline=None):
        if self.clock() < self.retry_at:
            raise CaptureUnavailable('rateLimitCooldown', self.retry_at)
        if self.inflight is not None and not self.inflight.done():
            raise CaptureUnavailable('captureStillPending')
        if deadline is None:
            return self._read(url, max_age)
        remaining = deadline - self.clock()
        if remaining <= 0:
            raise CaptureUnavailable('captureDeadline')
        # A stalled extra HTTP request must never keep the quote loop waiting.
        # Only the main thread applies evidence to a BuyerWindow.
        worker = ThreadPoolExecutor(max_workers=1)
        try:
            self.inflight = worker.submit(self._read, url, max_age)
            return self.inflight.result(timeout=min(8, remaining))
        except FutureTimeout as exc:
            raise CaptureUnavailable('captureDeadline') from exc
        finally:
            worker.shutdown(wait=False, cancel_futures=True)


class BuyerWindow:
    """Join latest-trades pages only across a verified common trade identity."""

    def __init__(self):
        self.trades = {}
        self.previous = {}
        self.anchored = False
        self.broken = False
        self.conflict = False
        self.pages = 0
        self.key = None

    def observe(self, row, fetch, now):
        result = dict(status='unknown', reason='invalidEvidence', netBuyers=None,
                      topBuyerShare=None, fundingStatus='unknown')
        try:
            start = timestamp(row['created'])
            end = start + WINDOW
            pool, mint, quote = (row[k] for k in ('pool', 'mint', 'quote'))
            if not all(WALLET.fullmatch(s) for s in (pool, mint, quote)) or mint == quote:
                return result
            key = (pool, mint, quote, start)
            if self.key is not None and key != self.key:
                return dict(result, reason='identityMismatch')
            self.key = key
            if not isfinite(now) or now < start:
                return result
            if now - start >= 86400:
                return dict(result, reason='outsideFeedRetention')
            try:
                raw = fetch(f'{TRADES_ORIGIN}/pools/{pool}/trades', 30)['data']
            except CaptureUnavailable as exc:
                return dict(result, reason=exc.reason, retryAt=exc.retry_at,
                            snapshotCount=self.pages)
            except (OSError, HTTPException, ValueError):
                return dict(result, reason='snapshotUnavailable', snapshotCount=self.pages)
            if not isinstance(raw, list) or len(raw) > PAGE_CAP:
                return result
            page = {}
            for trade in raw:
                trade_id = trade['id']
                if not isinstance(trade_id, str) or not trade_id:
                    return result
                a = trade['attributes']
                at = timestamp(a['block_timestamp'])
                # Retain only receipts that existed at the assessment clock.
                if at > now:
                    continue
                identity = (at, None, 0, Decimal(0))
                if start <= at < end:
                    if a.get('is_anomalous'):
                        return dict(result, reason='anomalousTrade')
                    wallet = a['tx_from_address']
                    if not WALLET.fullmatch(wallet):
                        return result
                    pair = a['from_token_address'], a['to_token_address']
                    if pair == (quote, mint):
                        amount, side = a['to_token_amount'], 1
                    elif pair == (mint, quote):
                        amount, side = a['from_token_amount'], -1
                    else:
                        return result
                    amount = Decimal(str(amount))
                    if not amount.is_finite() or amount <= 0 or abs(amount.adjusted()) > 60:
                        return result
                    identity = (at, wallet, side, amount)
                if (page.get(trade_id, identity) != identity or
                        self.trades.get(trade_id, identity) != identity):
                    self.conflict = True
                page[trade_id] = identity
            self.pages += 1
            oldest = min((v[0] for v in page.values()), default=float('inf'))
            # A full page can split trades with equal block time at its oldest edge.
            # Require a shared trade strictly inside that edge to bridge capped pages.
            begins_at_launch = len(raw) < PAGE_CAP or oldest < start
            overlap = any(k in self.previous and v[0] > oldest for k, v in page.items())
            latest = max((v[0] for v in page.values()), default=None)
            # Divergent histories cannot support a union. The oldest timestamp of
            # a capped page may legitimately be represented by only some trades.
            if latest is not None and any(
                k not in page and start <= v[0] < end and v[0] <= latest
                and (begins_at_launch or v[0] > oldest) for k, v in self.trades.items()
            ):
                self.conflict = True
            if begins_at_launch:
                self.anchored = True
                self.broken = False
            elif not overlap:
                self.broken = bool(self.previous)
                self.anchored = False
            repeated = self.pages > 1 and page == self.previous
            previous_latest = max((v[0] for v in self.previous.values()), default=None)
            self.trades.update(page)
            self.previous = page
            result.update(snapshotCount=self.pages, pageRows=len(raw),
                          anchoredAtLaunch=self.anchored, overlappingPage=overlap,
                          oldestTradeAt=oldest if page else None, newestTradeAt=latest,
                          repeatedPage=repeated,
                          pageSpanSeconds=latest-oldest if page else None,
                          gapSeconds=max(0, oldest-previous_latest)
                          if page and previous_latest is not None else None)
            if self.conflict:
                return dict(result, reason='conflictingTrade')
            if now < end:
                return dict(result, reason='windowOpen')
            if not self.anchored:
                return dict(result, reason='snapshotGap' if self.broken else 'truncatedWindow')
            if not any(v[0] >= end for v in page.values()):
                return dict(result, reason='windowEndUnconfirmed')
            totals = defaultdict(Decimal)
            count = 0
            for at, wallet, side, amount in self.trades.values():
                if start <= at < end:
                    totals[wallet] += side * amount
                    count += 1
            positive = [n for n in totals.values() if n > 0]
            share = max(positive) / sum(positive) if positive else None
            passes = len(positive) >= MIN_NET_BUYERS and share <= MAX_BUYER_SHARE
            return dict(result, status='pass' if passes else 'reject',
                        reason='eligible' if passes else 'buyerBreadthOrConcentration',
                        netBuyers=len(positive), topBuyerShare=float(share) if positive else None,
                        observedTrades=count)
        except (OSError, HTTPException, ValueError, TypeError, KeyError, AttributeError,
                DecimalException, OverflowError):
            return result


def buyer_evidence(row, fetch, now):
    return BuyerWindow().observe(row, fetch, now)
