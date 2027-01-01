from archive import *

if __name__ == "__main__":
    with ThreadPoolExecutor(8) as pool:
        list(
            pool.map(
                get,
                [
                    (s, "2026-12-" + str(d), k)
                    for k in ("metrics", "liquidationSnapshot")
                    for s in ("BCH", "ONDO", "OP")
                    for d in (21, 22, 23)
                ],
            )
        )
    for s in ("BCH", "ONDO", "OP"):
        subprocess.run(
            [
                "curl",
                "-fsS",
                "https://fapi.binance.com/fapi/v1/fundingRate?symbol="
                + s
                + "USDT&startTime=1797811200000&endTime=1798070399999",
                "-o",
                "data/" + s + ".json",
            ],
            check=True,
        )
