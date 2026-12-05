"""Measure net accumulation by transaction sender in a pool's first five minutes."""
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, DecimalException
from http.client import HTTPException
from math import isfinite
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


def buyer_evidence(row, fetch, now):
    """Freeze this result before entry. Unknown remains distinct from rejected.

    The latest-trades feed is limited to 300 trades and 24 hours. A post-window
    trade confirms the feed reached the end of the observation interval.
    Funding links cannot be inferred from sender addresses.
    """
    result = dict(status='unknown', reason='invalidEvidence', netBuyers=None,
                  topBuyerShare=None, fundingStatus='unknown')
    try:
        start = timestamp(row['created'])
        end = start + WINDOW
        pool, mint, quote = (row[k] for k in ('pool', 'mint', 'quote'))
        if not all(WALLET.fullmatch(s) for s in (pool, mint, quote)) or mint == quote:
            return result
        if not isfinite(now) or now < end:
            return dict(result, reason='windowOpen')
        if now - start >= 86400:
            return dict(result, reason='outsideFeedRetention')
        trades = fetch(f'{TRADES_ORIGIN}/pools/{pool}/trades', 30)['data']
        if not isinstance(trades, list) or len(trades) > PAGE_CAP:
            return result
        totals = defaultdict(Decimal)
        seen = {}
        earliest = float('inf')
        reached_end = False
        for trade in trades:
            a = trade['attributes']
            at = timestamp(a['block_timestamp'])
            earliest = min(earliest, at)
            if end <= at <= now:
                reached_end = True
            if not start <= at < end:
                continue
            if a.get('is_anomalous'):
                return dict(result, reason='anomalousTrade')
            wallet = a['tx_from_address']
            if not WALLET.fullmatch(wallet):
                return result
            pair = a['from_token_address'], a['to_token_address']
            if pair == (quote, mint):
                raw, side = a['to_token_amount'], 1
            elif pair == (mint, quote):
                raw, side = a['from_token_amount'], -1
            else:
                return result
            amount = Decimal(str(raw))
            if not amount.is_finite() or amount <= 0 or abs(amount.adjusted()) > 60:
                return result
            trade_id = trade['id']
            if not isinstance(trade_id, str) or not trade_id:
                return result
            identity = (at, wallet, side, amount)
            if trade_id in seen:
                if seen[trade_id] != identity:
                    return dict(result, reason='conflictingTrade')
                continue
            seen[trade_id] = identity
            totals[wallet] += side * amount
        if len(trades) == PAGE_CAP and earliest >= start:
            return dict(result, reason='truncatedWindow')
        if not reached_end:
            return dict(result, reason='windowEndUnconfirmed')
        positive = [n for n in totals.values() if n > 0]
        share = max(positive) / sum(positive) if positive else None
        passes = len(positive) >= MIN_NET_BUYERS and share <= MAX_BUYER_SHARE
        return dict(result, status='pass' if passes else 'reject',
                    reason='eligible' if passes else 'buyerBreadthOrConcentration',
                    netBuyers=len(positive), topBuyerShare=float(share) if positive else None,
                    observedTrades=len(seen))
    except (OSError, HTTPException, ValueError, TypeError, KeyError, AttributeError,
            DecimalException, OverflowError):
        return result
