"""Isolated paired paper test. No input from the outcome of an original trade."""
from collections import Counter

from comparison import Trial
from engine import Bot, fill, mid
from sentinel import veto, WINDOW


def gate(history, d, account):
    if len(history) != WINDOW:
        return "Vorlauf"
    reason = veto(history, d, account)
    if reason or account.id == "S2":
        # A sweep is a reversal. Do not require a one-minute trend.
        return reason
    e = history[-1]
    probe = Bot("cost")
    probe.cash = account.cash
    probe.enter(e, d)
    qty = probe.pos["qty"]
    reverse = fill(e, -d, qty)
    friction = abs(probe.pos["entry"] - reverse[0]) + (probe.pos["fee"] + reverse[1]) / qty
    if d * (mid(e) - mid(history[-61])) < friction:
        return "60s-Kosten"
    if d * (mid(e) - mid(history[-11])) <= 0:
        return "10s-Bestätigung"
    return None


class Candidate(Bot):
    def __init__(self, bot_id, history):
        super().__init__(bot_id)
        self.windows = history
        self.blocks = Counter()

    def enter(self, e, d):
        # Bot.step has already cleared pending. Never interfere with exits.
        reason = gate(self.windows[e["symbol"]], d, self)
        if reason:
            self.blocks["Fill/" + reason] += 1
            return
        super().enter(e, d)

    def step(self, ts, events, ideas, log):
        super().step(ts, events, ideas, log)
        if not self.pos and isinstance(self.pending, tuple):
            symbol, d = self.pending
            self.pending = None
            reason = gate(self.windows[symbol], d, self)
            if reason:
                self.rejected += 1
                self.blocks["Signal/" + reason] += 1
            else:
                self.pending = (symbol, d)


class Challenger(Trial):
    def __init__(self):
        # Use the same raw ideas as the control, with independent accounts.
        super().__init__(False)
        self.arena.bots = [Candidate(b.id, self.arena.history) for b in self.arena.bots]

    def snapshot(self):
        return dict(version="risk-confirm-v2", asof=self.arena.ts, thin=self.thin,
                    bots=[dict(id=b.id, equity=round(b.equity, 5), trades=b.trades,
                               wins=b.wins, open=bool(b.pos), rejected=b.rejected, gateBlocks=dict(b.blocks),
                               bookedCosts=round(b.fees + b.slip + b.spread, 5),
                               drawdown=round(b.dd, 5)) for b in self.arena.bots])
