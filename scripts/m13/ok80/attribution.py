"""Descriptive influence check, outside the preregistered tests."""
import pandas as pd

def run():
    x = pd.read_csv("execution.tmp")
    y = pd.read_csv("trades.tmp").query("venue=='OKX' and bp==10")
    keys = ["coin", "day"]
    values = y.set_index(keys + ["mode"]).net
    excluded = x[x.status != "ok"].set_index(keys).index.unique()
    rows = []
    for ms, a in x.groupby("offset"):
        diff = a.groupby(keys + ["mode"]).change.sum()
        scores = (diff + values).unstack().drop(index=excluded)
        if scores.isna().any().any():
            raise ValueError("unmatched")
        for control in ["instant", "liquid"]:
            d = scores.bundle - scores[control]
            rows.append(dict(ms=ms,control=control,n=len(d),delta=d.sum(),
                             better=(d>1e-8).sum(),worse=(d< -1e-8).sum(),
                             largest=d.idxmax()[0],contribution=d.max(),
                             without_largest=d.sum()-d.max()))
    pd.DataFrame(rows).to_csv("influence.csv",index=False,float_format="%.8f")

if __name__ == "__main__":
    run()
