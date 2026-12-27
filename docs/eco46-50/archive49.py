"""ECO49: offline audit of seven public OKX responses. Never infer absence from a cache miss."""
from pathlib import Path
import json
from hashlib import sha256

PIN = "3e04698ba0c01cfcf32e1d856c374eb8e2434fedf63af7eacd3b118eecc510d9"
PREFIX = "https://static.okx.com/cdn/okx/match/orderbook/pro/L2/"
BASE = Path(__file__).resolve().parents[1] / "check49"


def check(ok):
    if not ok:
        raise ValueError("Invalid ECO49 evidence")


def run(folder=BASE):
    raw = {p.stem: p.read_bytes() for p in sorted(Path(folder).glob("*.json"))}
    check(len(raw) == 7 and sha256(b"".join(raw.values())).hexdigest() == PIN)
    records = {k: json.loads(v) for k, v in raw.items()}
    for record in records.values():
        content = (bytes.fromhex(record["body_hex"]) if record["body"] is None
                   else record["body"].encode())
        check(record["result"] == 0 and len(content) == record["size"])
        check(sha256(content).hexdigest() == record["sha256"])
    for start in ("23", "26"):
        r = records[start]
        catalog = json.loads(r["body"])
        check(r["http"] == "200" and catalog["code"] == "0")
        data = catalog["data"]
        check(data["instrumentList"] == ["ALGO-USDT"])
        check(all(data[k] == v for k,v in r["payload"]["dateQuery"].items()))
        names = sorted(x["filename"] for group in data["details"] for x in group["groupDetails"])
        expected = [f"ALGO-USDT-SWAP-L2orderbook-400lv-2026-12-{d}.tar.gz"
                    for d in range(int(start), 26)]
        check(names == expected)
    control = records["control"]
    check(control["http"] == "206" and control["url"].endswith("2026-12-26.tar.gz"))
    check(control["size"] == 128 and control["body_hex"].startswith("1f8b08"))
    ages = []
    for depth in ("400","5000"):
        for suffix in ("","fresh"):
            r = records[depth+suffix]
            check(r["url"].split("?")[0] == PREFIX + f"{depth}lv/daily/20261227/"
                  f"ALGO-USDT-SWAP-L2orderbook-{depth}lv-2026-12-27.tar.gz")
            check(r["http"] == "404" and "<Code>NoSuchKey</Code>" in r["body"])
            ages.extend(int(h.split(":")[1]) for h in r["headers"] if h.startswith("age:"))
    check(len(ages) == 4 and min(ages) > 86400)
    return dict(state="BLOCKED", date="2026-12-27", last_catalog_date="2026-12-25",
                control_26_http=206, static_27_http=[404,404], min_age_seconds=min(ages),
                retrievable=False, origin_availability="UNKNOWN", exit_price=None)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
