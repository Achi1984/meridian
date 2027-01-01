from archive import *
import json

a = json.loads(Path("info.json").read_text())["symbols"]
v = json.loads(Path("rank.json").read_text())["volume"]
types = {s["symbol"]: s["underlyingType"] for s in a}
ranked = sorted([s for s in v if v[s]], key=lambda s: (-v[s], s))
coins = [s for s in ranked if types.get(s) == "COIN"][:100]
print(
    "unclassified",
    [s for s in ranked[: ranked.index(coins[-1]) + 1] if s not in types],
    flush=True,
)
Path("coins.json").write_text(json.dumps({s: v[s] for s in coins}, indent=2))
with ThreadPoolExecutor(10) as pool:
    list(
        pool.map(
            get,
            [
                (s[:-4], "2026-11", k)
                for s in coins
                if s not in ranked[:100]
                for k in ("klines", "fundingRate")
            ],
        )
    )
