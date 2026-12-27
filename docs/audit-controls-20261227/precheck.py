"""Reviewer-side checks. No fitting, simulation, market data output or archive creation."""

import csv, hashlib, sys, json
from pathlib import Path
from collections import Counter
import numpy as np
import pyarrow.parquet as pq
from datetime import datetime, timezone

HERE = Path(__file__).parent
BOUND = 1796083200000
END = "2026-12-01"


def check_index():
    with (HERE / "source_index.csv").open() as f:
        rows = list(csv.DictReader(f))
    nums = [int(x["number"]) for x in rows]
    if nums != sorted(set(nums)) or max(nums) != 3029:
        raise ValueError("inconsistent index")
    print(Counter(x["kind"] for x in rows))
    print("Gaps", sorted(set(range(1, 3030)) - set(nums)))


def inspect(re_dir, m_dir):
    records = []

    def inspect_file(p, end):
        with p.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        records.append(
            [
                p.name if p.parent == re_dir else str(p.relative_to(m_dir)),
                digest,
                end,
                "SPLIT_REQUIRED" if end >= END else "DATE_OK",
            ]
        )

    for f in ("rates.csv", "btc.csv", "coinbase.csv"):
        p = re_dir / f
        with p.open() as stream:
            it = csv.reader(stream)
            next(it)
            last = max(datetime.fromisoformat(x[0]).date().isoformat() for x in it)
        inspect_file(p, last)
    p = re_dir / "prices.parquet"
    inspect_file(
        p, str(pq.read_table(p, columns=["date"]).column(0).to_pandas().max().date())
    )

    def date(t):
        return datetime.fromtimestamp(int(t) / 1000, timezone.utc).date().isoformat()

    for f in (
        "m193/BTC_perp.npz",
        "m193/ETH_perp.npz",
        "m193/ALGO_perp.npz",
        "m194/ALGO_perp_1m.npz",
        "m194/ALGO_spot.npz",
        "m194/ALGO_perp.npz",
    ):
        with np.load(m_dir / f, allow_pickle=False) as a:
            stamp = a["time"]
            if not np.all(np.diff(stamp) > 0):
                raise ValueError(f)
            inspect_file(m_dir / f, date(stamp[-1]))
    for f in ["m194/ALGO_bars.json", "m193/ETH.json"] + [
        "m195transfer/" + s + ".json" for s in ("ADA", "DOGE", "SOL", "XRP")
    ]:
        with (m_dir / f).open() as stream:
            obj = json.load(stream)
        inspect_file(
            m_dir / f,
            date(max(max(x["time"] for x in obj["bars"]), max(map(int, obj["rates"])))),
        )
    return records


if __name__ == "__main__":
    check_index()
    records = inspect(*map(Path, sys.argv[1:]))
    print(Counter(r[-1] for r in records))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["source", "sha256", "last_date_utc", "scope"])
    writer.writerows(records)
