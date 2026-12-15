"""Reproduce the synthetic producer events in the cross-contract fixture."""
import copy
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "research"))
from spot_discovery import build, candles, collect, iso

NOW = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)


class Pages:
    def __init__(self, now, new=False):
        self.now, self.new = now, new

    def get(self, root, path, params=None):
        first = (params["page"] - 1) * 250 + 1
        rows = []
        for rank in range(first, first + 250):
            ident = "synthetic-new" if self.new and rank == 350 else f"coin-{rank}"
            rows.append({"id": ident, "symbol": f"s{rank}", "name": f"Coin {rank}",
                         "market_cap_rank": rank, "last_updated": iso(self.now), "current_price": 10,
                         "total_volume": 1000, "market_cap": 10000, "price_change_percentage_24h": 1})
        return rows


def scan(now, new, state, observations=None):
    rows, coverage = collect(Pages(now, new), now)
    return build(rows, coverage, observations or {}, state, now)[1]


state = scan(NOW, False, None)
state = scan(NOW + timedelta(minutes=1), True, state)
initial = copy.deepcopy(state["signals"][-1])

later_at = NOW + timedelta(minutes=10)
bars = []
for minute in (15, 10, 5):
    start = int((later_at - timedelta(minutes=minute)).timestamp() * 1000)
    bars.append([start, "10", "12", "9", "11", "0", start + 299999, "50"])
five, fifteen = candles(bars, later_at)
observation = {
    "market": {"exchange": "binance", "symbol": "NEWUSDT", "base": "NEW", "quote": "USDT",
               "identitySource": "coingecko-binance-ticker", "observedAt": iso(later_at)},
    "fiveMinute": five, "fifteenMinute": fifteen, "observedAt": iso(later_at), "status": "available",
}
state = scan(later_at, True, state, {"synthetic-new": observation})
print(json.dumps({"initial": initial, "later": state["signals"][-1]}))
