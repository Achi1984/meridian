"""Descriptive sensitivity only. Selection rules never see outcome columns."""

from replay import *


def sensitivity(f, passive=False):
    live = f[f.reason != "miss"].copy()

    def pnl(mult):
        return net(live, mult) + (0.0006 * mult if passive else 0)

    out = {}
    for m in (1, 2, 3):
        a = pnl(m)
        out[f"final_{m}"] = 1000 * (1 + a).prod()
    a = pnl(1)
    out["no5"] = 1000 * (1 + a.drop(a.nlargest(5).index)).prod()
    out["gross_bp"] = live.r.mean() * 10000
    out["net_bp"] = a.mean() * 10000
    return out


def extra(y):
    if y not in YEARS:
        raise ValueError("date")
    a, r, m = [pd.read_pickle(f"{s}{y}.pkl") for s in ("short", "reverse", "maker")]
    for df in (a, r, m):
        for col in ("signal", "start", "end"):
            check(df[col])
    result = {}
    for key, df, mode in [
        ("rank", a, "rank"),
        ("alpha", a, "alpha"),
        ("turn", a, "turn"),
        ("weak", a[a.weak], "rank"),
        ("reverse", r, "rank"),
        ("accel", a[a.accel], "rank"),
        ("no_warning", a[~a.warn], "rank"),
        ("maker", m, "rank"),
    ]:
        f = account(pick(df, mode))
        passive = key == "maker"
        result[key] = sensitivity(f, passive)
        live = f[f.reason != "miss"]
        best = (net(live) + (0.0006 if passive else 0)).groupby(live.s).sum().idxmax()
        result[key]["best"] = best
        result[key]["no_best"] = sensitivity(
            account(pick(df[df.s != best], mode)), passive
        )["final_1"]
    # Uncertainty of daily means, sampling full days rather than overlapping signals.
    deltas = pd.read_csv(f"days{y}.csv", index_col=0)
    rng = np.random.default_rng(y + 1819)
    x = deltas["rank"].to_numpy() * 1e4
    idx = rng.integers(len(x), size=(10000, len(x)))
    result["daily_rank_bp"] = [
        float(x.mean()),
        *np.quantile(x[idx].mean(axis=1), [0.025, 0.975]),
    ]
    return result


if __name__ == "__main__":
    for y in map(int, sys.argv[1:]):
        Path(f"stress{y}.json").write_text(
            json.dumps(extra(y), indent=2, allow_nan=False)
        )
