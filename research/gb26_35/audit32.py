"""Diagnostic only, no parameter selection. First modelled fill per active day."""

from features import *
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "gb16_25"))
from tape import audit

if __name__ == "__main__":
    rows = []
    for year in (2024, 2025, 2026):
        f = pd.read_csv(f"ledger_{year}.csv", float_precision="round_trip").query(
            "rule=='GB32'"
        )
        rows.extend(f.groupby(f.start // 1440).head(1).itertuples())
    with ThreadPoolExecutor(7) as pool:
        a = list(pool.map(audit, rows))
    Path("checks32.json").write_text(json.dumps(a, indent=2))
    print(
        len(a),
        sum("evidence" in x for x in a),
        sum(x.get("evidence", False) for x in a),
    )
