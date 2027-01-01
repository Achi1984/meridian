from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess, zipfile, sys


def get(job):
    symbol, month, kind = job
    if not "2023" <= month < "2027":
        raise ValueError("date lock")
    scale = "daily" if len(month) > 7 else "monthly"
    part = "" if kind != "klines" else "1m"
    name = "-".join(filter(None, [symbol + "USDT", part or kind, month])) + ".zip"
    path = Path("data") / name
    url = "/".join(
        filter(
            None,
            [
                "https://data.binance.vision/data/futures/um",
                scale,
                kind,
                symbol + "USDT",
                part,
                name,
            ],
        )
    )
    if path.exists():
        return
    tmp = path.with_suffix(".tmp")
    if not subprocess.call(
        ["curl", "-fs", "--max-time", "45", "-o", str(tmp), url]
    ) and zipfile.is_zipfile(tmp):
        tmp.rename(path)
    else:
        print("missing", name, flush=True)


if __name__ == "__main__":
    Path("data").mkdir(exist_ok=True)
    symbols = sys.argv[1:] or ["BTC", "ONDO", "BCH", "OP"]
    dates = [f"2026-12-{i}" for i in [21, 22, 23, 20]]
    months = [
        f"{y}-{m:02}"
        for y in (2026, 2025, 2024)
        for m in range(11 if y == 2026 else 12, 0, -1)
    ]
    with ThreadPoolExecutor(10) as pool:
        list(
            pool.map(
                get,
                [
                    (s, m, k)
                    for m in dates + months
                    for k in ["klines", "fundingRate"]
                    for s in symbols
                    if k == "klines" or (len(m) == 7 and s != "BTC")
                ],
            )
        )
