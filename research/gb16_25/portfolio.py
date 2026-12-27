from pathlib import Path
import pandas as pd, json, sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "gb01_15"))
from validate import metrics

r = pd.read_csv("extended.csv", index_col=0, parse_dates=True)
out = [metrics(r, n) for n in (41, 130)]
r.loc[:"2019"].corr().to_csv("train_corr.csv")
r.loc["2020":].corr().to_csv("later_corr.csv")
for x in out:
    del x["correlation"]
Path("dsr.json").write_text(json.dumps(out, indent=2))
