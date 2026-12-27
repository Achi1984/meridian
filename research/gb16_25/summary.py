"""Combine independent monthly accounts with equal initial capital."""

from pathlib import Path
import json
import pandas as pd, numpy as np

rows = []
for y in (2024, 2025, 2026):
    score = json.loads(Path(f"result{y}.json").read_text())
    stress = json.loads(Path(f"stress{y}.json").read_text())
    with np.load(f"paths{y}.npz") as raw:
        assert len(raw["final"]) == 10000
        assert np.isclose(np.median(raw["final"]), score["random"]["q05_med_q95"][1])
    for key in (
        "rank",
        "alpha",
        "turn",
        "weak",
        "reverse",
        "accel",
        "no_warning",
        "maker",
    ):
        z = score[key]
        q = stress[key]
        assert abs(z["final"] - q["final_1"]) < 0.0001
        rows.append(
            dict(
                year=y, mode=key, **z, **{k: v for k, v in q.items() if k != "final_1"}
            )
        )
pd.DataFrame(rows).to_csv("annual.csv", index=False, float_format="%.6f")
a = (
    pd.DataFrame(rows)
    .groupby("mode")[["final", "final_2", "final_3", "no5", "no_best"]]
    .mean()
)
a.to_csv("equal.csv", float_format="%.6f")
print(a)
