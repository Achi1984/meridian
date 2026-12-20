"""One prospective paired paper experiment. No coupling to account balances."""

import json
import logging
from pathlib import Path

from comparison import Trial
from challenger import Challenger
from runner import save


class Forward:
    """Observe committed seconds only. No extra subscription, order or DB write."""

    def __init__(self, path):
        self.path = Path(path) / "comparison-v1.json"
        self.trials = [Trial(False), Trial(True)]
        self.candidate = Challenger()
        self.candidate_error = None
        self.start = None
        self.error = None
        self.last = None
        self.saved = None

    def summary(self):
        return {
            "experiment": "cost-v1",
            "start": self.start,
            "observed": self.last,
            "error": self.error,
            "candidate": None if self.candidate_error else self.candidate.snapshot(),
            "candidate_error": self.candidate_error,
            "runs": [
                {
                    "filtered": t.filtered,
                    "asof": t.arena.ts,
                    "thin": t.thin,
                    "bots": [
                        {
                            "id": b.id,
                            "equity": round(b.equity, 4),
                            "drawdown": round(b.dd, 4),
                            "trades": b.trades,
                            "valid": b.model.n,
                            "wins": b.wins,
                            "costs": round(b.fees + b.slip + b.spread, 4),
                            "open": bool(b.pos),
                        }
                        for b in t.arena.bots
                    ],
                }
                for t in self.trials
            ],
        }

    def observe(self, group):
        if self.error:
            return
        try:
            self.last = group[0]["ts"]
            first = self.start is None
            if first:
                self.start = self.last
            cache = {}
            for trial in self.trials:
                trial.step(group, cache)
                del trial.arena.log[:-20]
            if not self.candidate_error:
                try:
                    self.candidate.step(group, cache)
                    del self.candidate.arena.log[:-20]
                except Exception as exc:
                    self.candidate_error = type(exc).__name__
                    logging.error("challenger halted: %s", self.candidate_error)
            if first or self.last // 60 != self.saved // 60:
                save(self.path, self.summary())
                self.saved = self.last
                if first:
                    self.publish()
        except Exception as exc:
            # This diagnostic must never take down the real paper stream.
            self.error = type(exc).__name__
            logging.error("comparison halted: %s", self.error)

    def publish(self):
        try:
            print(json.dumps(self.summary(), allow_nan=False))
        except Exception as exc:
            self.error = type(exc).__name__
            logging.error("comparison unavailable: %s", self.error)
