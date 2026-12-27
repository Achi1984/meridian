"""python -m research.ws20.replay /path/to/v12-data/output"""
import sys
import json
from pathlib import Path
import numpy as np
import pandas as pd
from research.ws20 import portfolio as p


def reconstruct(folder, factor):
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts/v12"))
    from challengers import falling
    from attribution import permits
    from sweep import run, DAY, BAR
    def read(name):
        return json.loads((folder/(name+".json")).read_text())
    report = read("report")["research"]
    start = report["start"]
    if report["end"] > 1798761600000 or report["end"]-start != 60*DAY or start % DAY:
        raise ValueError("locked or unexpected research period")
    history = read("history")
    bars = history["bars"][:42*96]
    if [b["time"] for b in bars] != list(range(start,start+42*DAY,BAR)):
        raise ValueError("unaligned archive")
    results = read("trades")
    phase = "quant-" if factor==1 else "quant_stress-"
    costs = dict(report["costs"],funding={int(t):v for t,v in history["rates"].items() if int(t)<start+42*DAY})
    mask = permits(bars,costs)
    execution = dict(costs,fee_bps=5*factor,slip_bps=2*factor)
    curves = {"LS21":results[phase+"LS21"]["daily"]}
    trades = {"LS21":results[phase+"LS21"]["trades"]}
    for name, votes in [("LS07",mask),("LS08",falling(bars,mask))]:
        nav = [1000.]
        for i in range(96,len(bars)+1,96):
            rec = run(bars[:i],"LS06",execution,votes)
            nav.append(rec["equity"])
        trades[name] = rec["trades"]
        curves[name] = (np.array(nav[1:])/nav[:-1]-1).tolist()
    for name, ref in p.ls.allocate(curves).items():
        np.testing.assert_allclose(ref["daily"],results[phase+name]["daily"],atol=1e-12,rtol=0)
    dates = pd.date_range(pd.Timestamp(start,unit="ms",tz="UTC"),periods=42)
    panel = pd.DataFrame(curves,index=dates).sort_index(axis=1)
    return panel, trades


def stress(panel, trades):
    """Fixed-path sensitivity. Reverse top five positive closed dollar PnLs on exit day.
    No re-sizing of source trades. Recompute allocation decisions on stressed series.
    """
    top = sorted([(t["net"],k,t["exit_time"]) for k,ts in trades.items() for t in ts
                  if t["net"] > 0],reverse=True)[:5]
    if len(top)<5:
        raise ValueError("insufficient winners")
    nav = 1000*(1+panel).cumprod()
    for net,k,ts in top:
        day = pd.Timestamp(ts,unit="ms",tz="UTC").normalize()
        if day not in nav.index:
            raise ValueError("invalid exit")
        nav.loc[day:,k] -= net
    return nav/nav.shift(fill_value=1000)-1


def main(folder):
    for factor in (1,2):
        panel, trades = reconstruct(folder,factor)
        print(panel.index[0],panel.index[-1],factor, p.correlations(panel),sep="\n")
        for label, x in [("base",panel),("ex5",stress(panel,trades))]:
            table, _, status = p.compare(x)
            print(label,status.value_counts().to_dict())
            print(table[(table.bp==factor*10)&(table.group=="all")].to_string(index=False))


if __name__=="__main__":
    main(Path(sys.argv[1]))
