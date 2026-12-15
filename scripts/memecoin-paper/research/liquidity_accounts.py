"""Matched, quote-only Solana accounts. All cash and bids use raw USDC units."""
from dataclasses import dataclass
from math import isfinite

from meme_paper_account import FEE, SIZE, START, UNIT


ARMS = ('baseline', 'liquidity', 'buyer', 'combined')
FILTERED = ('buyer', 'combined')
GUARDED = ('liquidity', 'combined')


@dataclass
class Position:
    qty: int
    opened: float
    previous_bid: int
    mark: int | None
    last_at: float
    missing_routes: int = 0
    signal: str | None = None
    sale_unavailable: bool = False
    expired: bool = False
    signal_at: float | None = None
    signal_bid: int | None = None


class Account:
    def __init__(self):
        self.cash = START
        self.realized = 0
        self.positions = {}
        self.closed = self.entries = self.sales_unavailable = 0
        self.peak = self.conservative_peak = START
        self.drawdown = self.conservative_drawdown = 0

    def equity(self):
        marks = [p.mark for p in self.positions.values()]
        floor = self.cash + sum(mark for mark in marks if mark is not None)
        return floor, None if None in marks else floor

    def record_drawdown(self):
        floor, equity = self.equity()
        self.conservative_peak = max(self.conservative_peak, floor)
        self.conservative_drawdown = max(self.conservative_drawdown,
                                         self.conservative_peak - floor)
        if equity is not None:
            self.peak = max(self.peak, equity)
            self.drawdown = max(self.drawdown, self.peak - equity)

    def report(self):
        floor, equity = self.equity()
        return dict(startUsdc=START/UNIT, cashUsdc=self.cash/UNIT,
                    entries=self.entries, closed=self.closed,
                    open=sum(not p.expired for p in self.positions.values()),
                    unresolved=sum(p.expired for p in self.positions.values()),
                    unpriced=sum(p.mark is None for p in self.positions.values()),
                    unavailableSalePositions=self.sales_unavailable,
                    realizedNetUsdc=self.realized/UNIT,
                    netUsdc=None if equity is None else (equity-START)/UNIT,
                    conservativeNetUsdc=(floor-START)/UNIT,
                    observedMaxDrawdownUsdc=self.drawdown/UNIT,
                    conservativeMaxDrawdownUsdc=self.conservative_drawdown/UNIT)


def positive_raw(value):
    return type(value) is int and value > 0


class Book:
    def __init__(self, arms=ARMS):
        self.accounts = {arm: Account() for arm in arms}
        self.seen = set()

    def active(self, mint):
        return any(mint in a.positions and not a.positions[mint].expired
                   for a in self.accounts.values())

    def enter(self, mint, qty, bid, buyer_status, at):
        if not isfinite(at) or buyer_status not in ('pass', 'reject', 'unknown'):
            raise ValueError('invalid entry evidence')
        if mint in self.seen:
            return []
        self.seen.add(mint)
        events = []
        for arm, a in self.accounts.items():
            reason = None
            if not positive_raw(qty) or not positive_raw(bid) or bid*100 < SIZE*95:
                reason = 'entryQuote'
            elif arm in FILTERED and buyer_status != 'pass':
                reason = 'buyer_' + buyer_status
            elif a.cash < SIZE + FEE:
                reason = 'capital'
            if reason:
                events.append(dict(event='entrySkipped', mint=mint, arm=arm, at=at, reason=reason))
                continue
            a.cash -= SIZE + FEE
            a.entries += 1
            a.positions[mint] = Position(qty, at, bid, bid-FEE, at)
            a.record_drawdown()
            events.append(dict(event='entry', mint=mint, arm=arm, at=at, qty=qty,
                               debitRaw=SIZE+FEE, resaleRaw=bid))
        return events

    def observe(self, mint, bid, at, no_route=False):
        if not isfinite(at) or (bid is not None and not positive_raw(bid)):
            raise ValueError('invalid observation')
        events = []
        for arm, a in self.accounts.items():
            p = a.positions.get(mint)
            if p is None or p.expired or at <= p.last_at:
                continue
            p.last_at = at
            age = at - p.opened
            event = dict(mint=mint, arm=arm, at=at, qty=p.qty)
            if age > 720:
                p.mark = None
                p.expired = True
                signal_at = p.signal_at if p.signal else p.opened + 600
                events.append(dict(event='unresolved', **event, reason=p.signal or 'time',
                                   signalAt=signal_at, signalBidRaw=p.signal_bid,
                                   waitedSeconds=at-signal_at, creditRaw=None, netRaw=None))
            elif bid is None:
                p.mark = None
                p.missing_routes = p.missing_routes + 1 if no_route else 0
                events.append(dict(event='quoteMissing', **event, noRoute=no_route))
                if (p.signal or age >= 600) and not p.sale_unavailable:
                    p.sale_unavailable = True
                    a.sales_unavailable += 1
                if arm in GUARDED and not p.signal and age < 600 and p.missing_routes >= 2:
                    p.signal = 'twoMissingRoutes'
                    p.signal_at = at
                    events.append(dict(event='exitSignal', **event, reason=p.signal))
            elif p.signal or age >= 600:
                signal_at = p.signal_at if p.signal else p.opened + 600
                credit = bid - FEE
                net = credit - SIZE - FEE
                a.cash += credit
                a.realized += net
                a.closed += 1
                del a.positions[mint]
                events.append(dict(event='exit', **event, reason=p.signal or 'time',
                                   bidRaw=bid, creditRaw=credit, netRaw=net,
                                   signalAt=signal_at, signalBidRaw=p.signal_bid,
                                   quoteDelaySeconds=at-signal_at))
            else:
                p.mark = bid - FEE
                net = bid - SIZE - 2*FEE
                if net >= 2*SIZE:
                    p.signal = 'target'
                elif 10*net <= -3*SIZE:
                    p.signal = 'stop'
                elif arm in GUARDED and 100*bid <= 80*p.previous_bid:
                    p.signal = 'resaleDrop'
                p.previous_bid = bid
                p.missing_routes = 0
                if p.signal:
                    p.signal_at, p.signal_bid = at, bid
                    events.append(dict(event='exitSignal', **event, reason=p.signal, bidRaw=bid))
            a.record_drawdown()
        return events

    def summary(self):
        return {arm: account.report() for arm, account in self.accounts.items()}
