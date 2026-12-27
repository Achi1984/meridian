from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "gb01_15"))
from archive import get, ThreadPoolExecutor

MONTHS = [
    f"{y}-{m:02}"
    for y in (2024, 2025, 2026)
    for m in range(1, 13)
    if "2024-02" <= f"{y}-{m:02}" <= "2026-11"
]
if __name__ == "__main__":
    Path("data").mkdir(exist_ok=True)
    with ThreadPoolExecutor(8) as pool:
        list(
            pool.map(
                get,
                [
                    (s, m, k)
                    for s in ("ETH", "BTC", "BCH", "OP", "ONDO")
                    for m in MONTHS
                    for k in ("klines", "fundingRate")
                    if k == "klines" or s not in ("BTC", "ETH")
                ],
            )
        )
