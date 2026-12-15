"""Public market data only. Three-minute quote observation for six perpetuals."""
import asyncio
import json
import sys
import time
from collections import deque
from pathlib import Path
from urllib.request import Request, urlopen

from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException

from hyperliquid_mm_followup import followup
from hyperliquid_mm_model import flow_gate, observe, order_flow

COINS = ("BTC", "ETH", "SOL", "HYPE", "SUI", "DOGE")
WINDOW = 180_000
TAPE_LIMIT = 100_000


def clock():
    return time.time_ns() // 1_000_000


def candles(coin):
    now = clock()
    payload = dict(type="candleSnapshot", req=dict(coin=coin, interval="1m",
                   startTime=now-32*60_000, endTime=now))
    request = Request("https://api.hyperliquid.xyz/info", data=json.dumps(payload).encode(),
                      headers={"Content-Type": "application/json", "User-Agent": "Meridian-Shadow/1"})
    with urlopen(request, timeout=12) as result:
        return [bar for bar in json.load(result) if bar["T"] < now]


async def read_market(socket, books, tapes, truncated):
    async for message in socket:
        packet = json.loads(message)
        channel, data = packet.get("channel"), packet.get("data")
        if channel == "l2Book" and data["coin"] in books:
            books[data["coin"]] = data
        elif channel == "trades":
            for trade in data:
                coin = trade["coin"]
                if coin in tapes:
                    if len(tapes[coin]) == TAPE_LIMIT:
                        truncated.add(coin)
                    tapes[coin].append({k:trade[k] for k in ("coin", "time", "tid", "side", "px", "sz")})


async def sample():
    books = dict.fromkeys(COINS)
    tapes = {coin:deque(maxlen=TAPE_LIMIT) for coin in COINS}
    truncated = set()
    started = clock()
    session = dict(startedAt=started, observations={}, followups={}, mode="shadow")
    reader = None
    try:
        async with connect("wss://api.hyperliquid.xyz/ws", open_timeout=12, close_timeout=3,
                           ping_interval=20, ping_timeout=20) as socket:
            for coin in COINS:
                for kind in ("trades", "l2Book"):
                    await socket.send(json.dumps(dict(method="subscribe", subscription=dict(type=kind, coin=coin))))
            reader = asyncio.create_task(read_market(socket, books, tapes, truncated))
            gates = dict.fromkeys(COINS)
            until = clock() + 60_000
            while clock() < until and not reader.done():
                for coin in COINS:
                    try:
                        flow = order_flow(coin, tapes[coin], clock())
                        gates[coin] = flow_gate(flow["signedImbalance"], gates[coin])
                    except (ValueError, KeyError, TypeError):
                        gates[coin] = None
                await asyncio.sleep(1)
            history = await asyncio.gather(*(asyncio.to_thread(candles, c) for c in COINS),
                                           return_exceptions=True)
            if reader.done():
                await reader
                raise ConnectionError("feed_closed_during_warmup")
            for coin, bars in zip(COINS, history):
                now = clock()
                if isinstance(bars, BaseException):
                    row = dict(coin=coin, status="unavailable", reason="candle_feed_unavailable")
                else:
                    row = observe(coin, books[coin], list(tapes[coin]), bars, now, gates[coin])
                if row["status"] == "observed":
                    row["publishedAt"] = clock()
                session["observations"][coin] = row
            starts = [r["publishedAt"] for r in session["observations"].values() if "publishedAt" in r]
            if starts:
                # A short tail allows prints and L2 to bracket the decision's expiry.
                await asyncio.wait({reader}, timeout=max(0, (max(starts)+WINDOW+2000-clock())/1000))
                for coin, row in session["observations"].items():
                    if "publishedAt" in row:
                        session["followups"][coin] = followup(row, list(tapes[coin]), books[coin], clock(),
                            continuous=not reader.done() and coin not in truncated)
            if reader.done():
                await reader
                raise ConnectionError("feed_closed")
    except (OSError, ValueError, TimeoutError, WebSocketException, KeyError, TypeError) as exc:
        session["feedError"] = type(exc).__name__
    finally:
        if reader is not None:
            reader.cancel()
            await asyncio.gather(reader, return_exceptions=True)
    for coin in COINS:
        session["observations"].setdefault(coin, dict(coin=coin, status="unavailable", reason="feed_unavailable"))
    session["endedAt"] = clock()
    return session


def main(path):
    state = json.loads(path.read_bytes()) if path.exists() else dict(sessions=[], totalSessions=0)
    session = asyncio.run(sample())
    state["sessions"] = [*state["sessions"][-47:], session]
    state["totalSessions"] += 1
    state["asOf"] = session["endedAt"]
    path.write_text(json.dumps(state, allow_nan=False, separators=(",", ":"))+"\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
