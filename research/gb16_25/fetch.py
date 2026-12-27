from pathlib import Path
import sys, json

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "gb01_15"))
from archive import get, ThreadPoolExecutor


def download(y, names):
    if y not in (2024, 2025, 2026):
        raise ValueError("locked")
    with ThreadPoolExecutor(10) as pool:
        list(
            pool.map(
                get,
                [
                    (s[:-4], f"{y}-11", k)
                    for s in [*names, "BTCUSDT"]
                    for k in ("klines", "fundingRate")
                    if k == "klines" or s != "BTCUSDT"
                ],
            )
        )


if __name__ == "__main__":
    Path("data").mkdir(exist_ok=True)
    for y in (2024, 2025, 2026):
        download(y, json.loads(Path(f"coins{y}.json").read_text()))
