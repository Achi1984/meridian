"""Review completed offline experiments. Nothing in this module enables orders."""
import json
from dataclasses import dataclass
from math import isfinite
from statistics import mean
from pathlib import Path


def register(folder, name, hypothesis, rules, costs, data_id):
    """One new file before each attempt. Keep even if a run fails."""
    if not name.isascii() or not name.isalnum() or not all(
            isinstance(x, str) and x.strip() for x in (hypothesis, rules, costs, data_id)):
        raise ValueError('incomplete card')
    card = dict(name=name, hypothesis=hypothesis, rules=rules, costs=costs, data_id=data_id)
    with (Path(folder) / (name + '.json')).open('x') as out:
        json.dump(card, out, sort_keys=True)


@dataclass(frozen=True)
class Trade:
    symbol: str
    start: int
    end: int
    gross: float   # before costs, in units of initial planned risk
    cost: float    # fees and slippage in R
    funding: float # signed cashflow in R, zero requires evidence

    def net(self, multiplier=1):
        return self.gross - multiplier * self.cost + self.funding


def assess(train, unseen, random_means, attempts, *, paper_days, paper_trades,
           violations, independent, drills):
    """Caller supplies disjoint time folds and comparable random-entry simulations."""
    rows = [*train, *unseen]
    if (not train or not unseen or type(attempts) is not int or attempts < 1
            or independent is not True or any(
                not t.symbol or type(t.start) is not int or type(t.end) is not int
                or not 0 <= t.start < t.end
                or not all(type(x) in (float, int) and isfinite(x)
                           for x in (t.cost, t.gross, t.funding)) or t.cost <= 0
                for t in rows)):
        return 'DATA'
    if max(t.end for t in train) >= min(t.start for t in unseen):
        return 'OVERLAP'
    old, new = (mean(t.net() for t in fold) for fold in (train, unseen))
    if old <= .05 or new <= .05 or new < old / 2:
        return 'EDGE'
    if mean(t.net(2) for t in unseen) <= 0:
        return 'COST'
    symbols = {t.symbol for t in unseen}
    if (len(unseen) < 200 or len(symbols) < 2 or
            max(t.end for t in unseen) - min(t.start for t in unseen) < 365*86400):
        return 'COVERAGE'
    if (sum(sorted(t.net() for t in unseen)[:-10]) <= 0
            or any(sum(t.net() for t in unseen if t.symbol != s) <= 0 for s in symbols)):
        return 'CONCENTRATION'
    if len(random_means) < 1000 or not all(type(x) in (float, int) and isfinite(x)
                                           for x in random_means):
        return 'BASELINE'
    p = (1 + sum(x >= new for x in random_means)) / (1 + len(random_means))
    if p * attempts > .05:
        return 'MULTIPLE_TESTS'
    if (any(type(x) is not int for x in (paper_days, paper_trades, violations))
            or paper_days < 30 or paper_trades < 60 or violations != 0 or drills is not True):
        return 'PAPER'
    return 'REVIEW_ONLY'
