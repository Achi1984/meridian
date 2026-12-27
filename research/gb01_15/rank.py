import re, subprocess, zipfile, csv, io, json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def fetch(url):
    return subprocess.run(
        ["curl", "-fs", "--max-time", "35", url], capture_output=True
    ).stdout


def turnover(s):
    file = Path("rank") / (s + ".txt")
    if not file.exists():
        data = fetch(
            "https://data.binance.vision/data/futures/um/monthly/klines/"
            + s
            + "/1d/"
            + s
            + "-1d-2026-10.zip"
        )
        if not data:
            return (s, None)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            rows = list(csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))))
            v = sum(
                float(r[7])
                for r in rows
                if r[0].isdigit() and 1790812800000 <= int(r[0]) < 1793491200000
            )
            file.write_text(str(v))
    return (s, float(file.read_text()))


if __name__ == "__main__":
    Path("rank").mkdir(exist_ok=True)
    base = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/futures/um/monthly/klines/"
    url = base
    names = set()
    while url:
        page = fetch(url).decode()
        assert "ListBucketResult" in page
        names.update(re.findall(r"klines/([^/<>]+USDT)/</Prefix>", page))
        url = (
            base + "&marker=" + re.search("<NextMarker>(.*?)</NextMarker>", page)[1]
            if "<IsTruncated>true" in page
            else ""
        )
    names.discard("BTCUSDT")
    print(len(names), flush=True)
    with ThreadPoolExecutor(16) as pool:
        vols = dict(pool.map(turnover, sorted(names)))
    out = sorted([s for s in vols if vols[s]], key=lambda s: (-vols[s], s))[:100]
    Path("rank.json").write_text(json.dumps(dict(top=out, volume=vols)))
