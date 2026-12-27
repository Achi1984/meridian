"""Use independent GB18, 19, 21 agent implementations on PYTHONPATH."""

from replay import *
from ref19 import path
from ref21 import rising


def verify(year, with_claude=True):
    if year not in YEARS:
        raise ValueError("date")
    a = pd.read_pickle(f"short{year}.pkl")
    check(a.start)
    checks = 0
    for mode in ("rank", "turn", "alpha"):
        f = pick(a, mode)
        rows = list(f[["start", "end", "s"]].itertuples(index=False, name=None))
        assert path(rows) == list(
            account(f)[["start", "end", "s"]].itertuples(index=False, name=None)
        )
        checks += len(rows)
    for symbol, g in a.groupby("s"):
        v = prices(symbol, year).volume
        vals = v.tolist()
        for k, r in zip(g.signal - v.index[0], g.accel):
            assert rising(vals[k - 10 : k + 1]) == r
    print(year, "rows", checks, "volumes", len(a), flush=True)
    if with_claude:
        from ref18 import choose

        ref = pick(a).set_index("start").s
        for t, g in a.groupby("start"):
            assert ref.at[t] == choose(list(zip(g.s, g.coin, g.btc, g.eth)))
        print("Claude", len(ref))


if __name__ == "__main__":
    for year in map(int, sys.argv[1:]):
        verify(year)
