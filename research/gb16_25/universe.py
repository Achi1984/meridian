"""Rebuild October turnover with delisted tickers from GB04 archive list."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import zipfile, csv, io, json, subprocess


def volume(job):
    y, s = job
    if y not in (2024, 2025):
        raise ValueError("date lock")
    url = f"https://data.binance.vision/data/futures/um/monthly/klines/{s}/1d/{s}-1d-{y}-10.zip"
    path = Path("oct") / f"{s}-{y}"
    if path.exists():
        return
    for _ in range(2):
        a = subprocess.run(
            ["curl", "-s", "-w", "%{http_code}", "--max-time", "25", url],
            capture_output=True,
        ).stdout
        if a[-3:] == b"404":
            path.write_text("0")
            return
        if a[-3:] == b"200" and zipfile.is_zipfile(io.BytesIO(a[:-3])):
            with zipfile.ZipFile(io.BytesIO(a[:-3])) as z:
                rows = list(csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))))
                vals = [float(r[7]) for r in rows if r[0].isdigit()]
                path.write_text(str(sum(vals)))
                return
    print("gap", job, flush=True)


if __name__ == "__main__":
    Path("oct").mkdir(exist_ok=True)
    symbols = sorted(json.load(open("rank.json"))["volume"])
    types = {
        r["symbol"]: r["underlyingType"]
        for r in json.load(open("info.json"))["symbols"]
    }
    names = [s for s in symbols if types.get(s, "COIN") == "COIN"]
    with ThreadPoolExecutor(18) as pool:
        list(pool.map(volume, [(y, s) for s in names for y in [2024, 2025]]))
    for y in (2024, 2025):
        vols = {s: float((Path("oct") / f"{s}-{y}").read_text()) for s in names}
        top = sorted([s for s in vols if vols[s] > 0], key=lambda s: (-vols[s], s))[
            :100
        ]
        print(y, len(top), [s for s in top if s not in types])
        Path(f"coins{y}.json").write_text(
            json.dumps({s: vols[s] for s in top}, indent=2)
        )
