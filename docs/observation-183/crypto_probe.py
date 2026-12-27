"""Offline synthetic schema rehearsal for seven feeds. No trading logic or API.

Only FIRST editions, normalized exclusive ends and settlement events on blind's
dummy UTC day. The five-second test deadline is artificial. No evidence of
vendor publication times, contract metadata, actual rates, 28-day warmup,
execution prices, rights or availability. Revisions belong to blind.py.
"""
from blind import START, END, LIMIT

MINUTE = 60_000
PEERS = ("ADA", "DOGE", "ETH", "SOL", "XRP")
# Labels identify required field semantics. There are no prices or monetary values.
SPECS = {
    "execution": (PEERS, (15,), "OHLC_USDT+contracts"),
    "paths": (("ALGO",), (1, 15), "OHLC_USDT+contracts"),
    "funding": (PEERS + ("ALGO",), (480,), "realizedRate_decimal"),
    "pressure": (("ALGO_SPOT", "ALGO_UM"), (15,), "ALGO_total+taker_buy"),
    "strength": (("ALGO_UM",), (15,), "ALGO_total+taker_buy+close_USDT"),
    "interest": (("ALGO_UM",), (5,), "sumOpenInterest_quantity"),
    "phase": (("BTC_UM", "ETH_UM"), (15,), "OHLC_USDT+base"),
}


def _grid():
    for domain, (symbols, periods, units) in SPECS.items():
        for symbol in symbols:
            # Spot archive format since 2025, not a general REST assumption.
            scale = 1000 if symbol == "ALGO_SPOT" else 1
            for period in periods:
                step = period * MINUTE
                for close in range(START + step, END + 1, step):
                    event = close if domain == "interest" else close - step
                    if domain == "funding":
                        close = event  # UTC settlement day [00:00, 24:00)
                    yield (domain, symbol, period, event * scale), (close, scale, units)


def fixture():
    return [dict(domain=d, symbol=s, period=p, raw=t, clock="us" if scale == 1000 else "ms",
                 units=u, final=True, published=c+500, received=c+900, stored=c+950,
                 payload="SYNTHETIC", version=1)
            for (d,s,p,t), (c,scale,u) in _grid()]


def check(rows):
    """Raise on omissions, duplicates, cadence drift, unexpected fields or late data."""
    expected = dict(_grid())
    fields = {"domain","symbol","period","raw","clock","units","final","published",
              "received","stored","payload","version"}
    for row in rows:
        if (type(row) is not dict or set(row) != fields
                or any(type(row[k]) is not str for k in ("domain","symbol","clock","units","payload"))
                or any(type(row[k]) is not int for k in ("period","raw","published","received","stored","version"))
                or row["payload"] != "SYNTHETIC" or row["version"] != 1 or row["final"] is not True):
            raise ValueError("invalid test schema")
        key = row["domain"], row["symbol"], row["period"], row["raw"]
        if key not in expected:
            raise ValueError("unexpected or repeated interval")
        close, scale, units = expected.pop(key)
        if row["units"] != units or row["clock"] != ("us" if scale == 1000 else "ms"):
            raise ValueError("unit mismatch")
        if not close <= row["published"] <= row["received"] <= row["stored"] <= close + LIMIT:
            raise ValueError("unavailable at dummy deadline")
    if expected:
        raise ValueError("missing intervals")
    return "LOCKED"
