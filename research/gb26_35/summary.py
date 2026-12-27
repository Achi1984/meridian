from features import *
import hashlib


def main():
    curves = pd.read_csv("daily_trio.csv", index_col=0, parse_dates=True)
    if curves.index.max() >= pd.Timestamp("2027-01-01"):
        raise ValueError("date")
    monthly = (1 + curves).resample("ME").prod() - 1
    annual = (1 + curves).resample("YE").prod() - 1
    monthly.to_csv("months.csv")
    annual.to_csv("years.csv")
    print(annual.T.assign(positive=(monthly > 0).sum()))
    a = pd.concat(
        [
            pd.read_csv("score_" + str(y) + ".csv").assign(year=y)
            for y in range(2024, 2027)
        ]
    )
    a.groupby("rule")[["final", "double", "triple", "no5", "no_best"]].mean().to_csv(
        "november.csv"
    )
    paths = set()
    for p in ["trio", "2024", "2025", "2026"]:
        months, names = window(p)
        for m in months:
            for s in set(names + ["BTC", "ETH"]):
                for kind in (["1m", "fundingRate"] if s in names else ["1m"]):
                    paths.add(ROOT / f"{s}USDT-{kind}-{m}.zip")
    out = []
    for f in sorted(paths):
        with f.open("rb") as h:
            out.append(hashlib.file_digest(h, "sha256").hexdigest() + "  " + str(f))
    digest = Path("archive.sha256")
    txt = "\n".join(out) + "\n"
    if digest.exists() and digest.read_text() != txt:
        raise ValueError("input revision")
    digest.write_text(txt)


if __name__ == "__main__":
    main()
