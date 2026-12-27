from features import *
from study import outcome

RULES = (
    "GB18",
    "GB26",
    "GB27",
    "GB28",
    "rest",
    "GB29_second",
    "GB29_mid",
    "GB30",
    "GB31",
    "GB32",
    "GB33",
)


def candidates(a, rule):
    if rule not in RULES:
        raise ValueError(rule)
    b = a.base
    use = {
        "GB26": a.early,
        "GB27": a.bounce,
        "GB32": a.bounce,
        "GB28": b & a.cont,
        "rest": b & ~a.cont,
        "GB30": b & a.leader,
        "GB33": b & a.breadth,
    }.get(rule, b)
    key = "oldrank" if rule in ("GB27", "GB32") else "rank"
    return (
        a.loc[use, ["k", "s", key, "limit"]]
        .sort_values(["k", key, "s"])
        .reset_index(drop=True)
    )


def choose(a, rule, omit=None):
    if omit is not None:
        a = a[a.s != omit]
    if rule.startswith("GB29"):
        g = a.groupby("k")
        size = g.s.transform("size")
        ix = (size - 1) // 2 if rule == "GB29_mid" else np.minimum(size - 1, 1)
        return a[g.cumcount() == ix]
    return a.drop_duplicates("k")


def trade(data, i, limit=None, dynamic=False):
    o, h, l, c, ft, fr, flips = data
    price = o[i]
    if limit is None:
        j, r, amb, why = outcome(o, h, l, c, i, -1, False)
    else:
        price = limit
        if o[i] >= price or h[i] <= price:
            return None
        if h[i] >= price * 1.015:
            j, r, amb, why = i, -0.015, False, "stop"
        elif i == len(c) - 1:
            j, r, amb, why = i, 1 - c[i] / price, False, "end"
        else:
            saved = o[i], l[i]
            try:
                o[i] = l[i] = price
                j, r, amb, why = outcome(o, h, l, c, i, -1, False)
            finally:
                o[i], l[i] = saved
    if dynamic:
        ix = flips.searchsorted(i + 1)
        if ix < len(flips) and flips[ix] + 1 <= j:
            j = flips[ix] + 1
            r = 1 - o[j] / price
            amb = False
            why = "buyers"
    x, y = ft.searchsorted([i, j], side="right")
    fund = -np.dot(fr[x:y], c[ft[x:y] - 1] / price)
    cost = (0.0002 if limit is not None else 0.0008) + 0.0008 * (1 - r)
    return j, r, fund, cost, why, amb, price


def play(a, data, rule, omit=None):
    q = choose(a, rule, omit)
    k = q.k.to_numpy()
    s = q.s.to_numpy()
    limit = q.limit.to_numpy()
    ix = attempts = 0
    rows = []
    while ix < len(k):
        i = k[ix] + 1
        attempts += 1
        hit = trade(
            data[s[ix]], i, limit[ix] if rule == "GB32" else None, rule == "GB31"
        )
        if hit is None:
            ix += 1
            continue
        rows.append((s[ix], i, *hit))
        ix = k.searchsorted(hit[0], side="left")
    f = pd.DataFrame(
        rows, columns="s i j r funding cost reason ambiguous price".split()
    )
    f["net"] = f.r - f.funding - f.cost
    return f, attempts


def result(f, m=1, drop=0):
    a = f.net - (m - 1) * (f.cost + f.funding.clip(lower=0))
    if drop:
        a = a.drop(a.nlargest(drop).index)
    eq = np.r_[1, (1 + a.to_numpy()).cumprod()]
    return dict(
        n=len(a),
        win=float((a > 0).mean()) if len(a) else None,
        final=1000 * eq[-1],
        drawdown=float(max(1 - eq / np.maximum.accumulate(eq))),
        bp=float(a.mean() * 1e4) if len(a) else None,
    )


def daily(f, t, data):
    # End-of-day equity includes open positions, entry cost and accrued funding.
    marks = np.ones(len(t) // 1440)
    equity = 1.0
    cursor = 0
    for row in f.itertuples():
        i, j = row.i, row.j
        first = i // 1440
        last = j // 1440
        marks[cursor:first] = equity
        if last > first:
            o, h, l, c, ft, fr, _ = data[row.s]
            for day in range(first, last):
                end = (day + 1) * 1440 - 1
                x, y = ft.searchsorted([i, end], side="right")
                funding = -np.dot(fr[x:y], c[ft[x:y] - 1] / row.price)
                marks[day] = equity * (
                    2 - c[end] / row.price - (row.cost - 0.0008 * (1 - row.r)) - funding
                )
        cursor = last
        equity *= 1 + row.net
    marks[cursor:] = equity
    return marks / np.r_[1.0, marks[:-1]] - 1


def run(p):
    t, data, a, diag = panel(p)
    scores = []
    daily_returns = {}
    logs = []
    for rule in RULES:
        q = candidates(a, rule)
        f, attempts = play(q, data, rule)
        best = f.groupby("s").net.sum().idxmax()
        alt, _ = play(q, data, rule, best)
        score = dict(
            rule=rule,
            signals=len(q),
            attempts=attempts,
            **result(f),
            double=result(f, 2)["final"],
            triple=result(f, 3)["final"],
            no5=result(f, drop=5)["final"],
            best=best,
            no_best=result(alt)["final"],
            gross_bp=f.r.mean() * 10000,
            ambiguous=f.ambiguous.sum(),
        )
        scores.append(score)
        daily_returns[rule] = daily(f, t, data)
        assert np.isclose(
            np.prod(1 + daily_returns[rule]) * 1000, score["final"], atol=1e-10
        )
        logs.append(f.assign(rule=rule, start=t[f.i], end=t[f.j]))
    d = pd.DataFrame(daily_returns, index=pd.to_datetime(t[::1440], unit="m"))
    d.to_csv(f"daily_{p}.csv")
    d.corr().to_csv(f"corr_{p}.csv")
    pd.concat(logs).to_csv(f"ledger_{p}.csv", index=False)
    pd.DataFrame(
        diag, index=[1, 5, 15], columns=["alerts", "hits", "breaks", "preceded"]
    ).to_csv(f"alert_{p}.csv")
    table = pd.DataFrame(scores)
    table.to_csv(f"score_{p}.csv", index=False)
    print(
        p,
        table[["rule", "n", "final", "bp"]].round(3).to_string(index=False),
        flush=True,
    )


if __name__ == "__main__":
    for p in sys.argv[1:]:
        run(p)
