"""Optional GB08 diagnostic. Requires independently confirmed complete liquidation tape."""

from study import *


def annotate(f, tape, covered):
    left = minute("2026-12-21 01:30")
    right = minute("2026-12-23 01:30")
    check(tape.minute)
    check(f.signal)
    for symbol in ["BCH", "ONDO", "OP"]:
        if covered.get(symbol) != [left, right]:
            raise ValueError("coverage")
    if (
        not tape.side.isin(["BUY", "SELL"]).all()
        or not (tape.usdt > 0).all()
        or not np.isfinite(tape.usdt).all()
    ):
        raise ValueError("tape")
    total = tape.groupby(["s", "minute", "side"]).usdt.sum()
    # Long breakout with short liquidations, or short breakout with long liquidations.
    return np.array(
        [
            total.get((x.s, x.signal, "BUY" if x.d == 1 else "SELL"), 0) > 0
            for x in f.itertuples()
        ]
    )


if __name__ == "__main__":
    source = Path("liquidations.csv")
    coverage = Path("coverage.json")
    if not source.exists() or not coverage.exists():
        print("BLOCKED: no verified tape")
    else:
        f = pd.read_csv("event_trades.csv")
        flags = annotate(f, pd.read_csv(source), json.loads(coverage.read_text()))
        print({str(k): stats(f[flags == k]) for k in (False, True)})
