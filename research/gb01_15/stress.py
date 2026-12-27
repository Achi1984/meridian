from study import *


def detail(p):
    data = pd.read_pickle(p + ".pkl")  # trusted local output from study.py
    out = {}
    for v in ["base", "long", "short"]:
        f = select(data, v)
        best = net(f).groupby(f.s).sum().idxmax()
        out[v] = dict(
            gross_bp=f.r.mean() * 10000,
            fee_only_4bp=float((1 + f.r - 0.0004 * (2 + f.d * f.r)).prod() * 1000),
            double=stats(f, 2),
            triple=stats(f, 3),
            no5=stats(f, drop=5),
            best=best,
            omit=stats(select(data, v, best)),
            funding_bp=f.funding.mean() * 10000,
            exits=f.reason.value_counts().to_dict(),
        )
    return out


if __name__ == "__main__":
    Path("stress.json").write_text(
        json.dumps({p: detail(p) for p in ["event", "history", "top"]}, indent=2)
    )
