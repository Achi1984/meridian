"""Count distinct episodes above the common market target."""
from pathlib import Path
import sys
import pandas as pd
from joint import KEY,trend51


def run(out):
    rows=[]
    for key,g in pd.read_csv(out/'daily.csv').groupby(KEY,sort=False):
        month=g.date.str[:7]
        first=month!=month.shift()
        bad=g.peak>.4+1e-10
        start=bad&~bad.shift(fill_value=False)
        initial=month==month.iloc[0]
        rows.append(dict(zip(KEY,key),episodes=start.sum(),on_reset=(start&first).sum(),
            later=(start&~first).sum(),longest=bad.groupby(start.cumsum()).sum().max(),
            first_month_days=(bad&initial).sum(),later_peak_pct=100*g.peak[~initial].max()))
    trend51.write(rows,out,'breaches')


if __name__=='__main__':
    run(Path(sys.argv[1]))
