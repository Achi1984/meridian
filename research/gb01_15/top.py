from archive import *
import json

if __name__ == "__main__":
    names = json.loads(Path("coins.json").read_text())
    with ThreadPoolExecutor(12) as pool:
        list(
            pool.map(
                get,
                [
                    (s[:-4], "2026-11", k)
                    for s in names
                    for k in ("klines", "fundingRate")
                ],
            )
        )
