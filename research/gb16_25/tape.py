"""GB22: first order attempt on each active UTC day. Binance aggTrades proxy."""

import pandas as pd, numpy as np, zipfile, io, json, sys, subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor


def audit(q):
    d = pd.Timestamp(q.start, unit="m")
    if d.year not in (2024, 2025, 2026) or d.month != 11:
        raise ValueError("date")
    symbol = q.s + "USDT"
    url = f"https://data.binance.vision/data/futures/um/daily/aggTrades/{symbol}/{symbol}-aggTrades-{d.date()}.zip"
    item = dict(
        symbol=q.s, minute=q.start, limit=q.price, proxy=q.reason != "miss", url=url
    )
    raw = subprocess.run(
        ["curl", "-fs", "--max-time", "100", "--max-filesize", "180000000", url],
        capture_output=True,
    ).stdout
    if not zipfile.is_zipfile(io.BytesIO(raw)):
        return item
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        with z.open(z.namelist()[0]) as src:
            cols = src.readline().decode().strip().split(",")
            if "transact_time" not in cols or "is_buyer_maker" not in cols:
                return item
            start = q.start * 60000
            for chunk in pd.read_csv(
                src,
                names=cols,
                usecols=["price", "transact_time", "is_buyer_maker", "quantity"],
                chunksize=100000,
            ):
                sel = chunk[
                    (chunk.transact_time >= start)
                    & (chunk.transact_time < start + 60000)
                ]
                if len(sel):
                    trade = sel[
                        (sel.transact_time >= start + 250)
                        & (sel.price > q.price)
                        & (~sel.is_buyer_maker)
                    ]
                    if "first" not in item:
                        item.update(
                            first=float(sel.price.iloc[0]), aggressive_quote=0.0
                        )
                    item["aggressive_quote"] += float(
                        (trade.price * trade.quantity).sum()
                    )
                    if len(trade) and "ms" not in item:
                        item["ms"] = int(trade.transact_time.iloc[0] - start)
                if chunk.transact_time.iloc[-1] >= start + 60000:
                    break
    if "first" in item:
        item["evidence"] = item["first"] < q.price and item["aggressive_quote"] >= 1000
    return item


if __name__ == "__main__":
    for year in map(int, sys.argv[1:]):
        if year not in (2024, 2025, 2026):
            raise ValueError("date")
        f = pd.read_csv(f"maker{year}.csv", float_precision="round_trip")
        daily = f.groupby(f.start // 1440).head(1)
        with ThreadPoolExecutor(4) as pool:
            result = list(pool.map(audit, daily.itertuples()))
        Path(f"tape{year}.json").write_text(json.dumps(result, indent=2))
        print(
            year,
            len(result),
            sum("evidence" in x for x in result),
            sum(x.get("evidence", False) for x in result),
            flush=True,
        )
