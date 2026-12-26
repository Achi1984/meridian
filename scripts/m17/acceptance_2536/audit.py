"""Read-only acceptance check for the published M17.07 aggregates (#2536)."""
import csv
from datetime import datetime
import hashlib
import io
import json
import math
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

CSV = Path(__file__).parent.parent / "research2531" / "trials.csv"
PIN = "aeb3284017c2889eefa0729ff313dd81bff1c1630b6f669db977a809c482ae58"
MARKETS = ("BTC-USDT", "ETH-USDT")
RULES = ("rebound", "surge", "lag", "lead", "weekend")
EXPECTED = {(m, r) for m in MARKETS for r in RULES}
SPEC = "version market partner rule condition reason entry exit stop regime source sha256 sample side_bp".split()
METRICS = (
    "n blocked mean_net mean_stress baseline hold_net gross mean_cost ex5_sum "
    "positive_years posthoc_stress_ex5_sum net_sum_2020 net_sum_2021 net_sum_2022 "
    "net_sum_2023 zero_context zero_execution"
).split()
HEADER = SPEC + ["id"] + METRICS + ["verdict", "failed"]


def guard():
    if datetime.now(ZoneInfo("Europe/Vienna")).year >= 2027:
        raise SystemExit("Gesperrt. Keine Auswertung.")


def read_source():
    guard()
    return CSV.read_bytes()


def inspect(raw):
    guard()
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8")), strict=True)
    if reader.fieldnames != HEADER:
        raise ValueError("schema")
    ids, seen, report = set(), set(), []
    for row in reader:
        if None in row or any(row[k] is None or (not row[k].strip() and k != "failed") for k in HEADER):
            raise ValueError("missing or extra value")
        key = market, rule = row["market"], row["rule"]
        if key not in EXPECTED or key in seen or row["id"] in ids:
            raise ValueError("unknown or duplicate identity")
        seen.add(key)
        ids.add(row["id"])
        spec = {k: row[k] for k in SPEC}
        spec["side_bp"] = int(spec["side_bp"])
        identity = hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()
        if (row["version"] != f"m17.07-v1-{market}-{rule}" or identity != row["id"]
                or row["partner"] != MARKETS[market == MARKETS[0]]):
            raise ValueError("identity mismatch")
        x = {k: float(row[k]) for k in METRICS}
        if not all(map(math.isfinite, x.values())):
            raise ValueError("nonfinite metric")
        n = int(row["n"])
        if n <= 5:
            raise ValueError("insufficient sample for combined stress")
        years = sum(x[f"net_sum_{year}"] > 0 for year in range(2020, 2024))
        checks = {"sample": n >= 30, "net": x["mean_net"] > 0,
                  "stress": x["mean_stress"] > 0, "ex5": x["ex5_sum"] > 0,
                  "baseline": x["mean_net"] > x["baseline"], "years": years >= 3}
        failed = "|".join(k for k, ok in checks.items() if not ok)
        if (years != x["positive_years"] or failed != row["failed"]
                or row["verdict"] != ("reject" if failed else "research_only")):
            raise ValueError("screen mismatch")
        combined = x["posthoc_stress_ex5_sum"] / (n - 5)
        reasons = [failed] if failed else []
        if combined <= 0:
            reasons.append("combined_stress")
        reasons.extend(["no_oos", "review_pending"])
        report.append(f"{row['version']} n={n} stress_ex5_mean={combined:+.4%} BLOCK {'|'.join(reasons)}")
    if seen != EXPECTED:
        raise ValueError("incomplete coverage")
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("published CSV changed")
    return report


if __name__ == "__main__":
    try:
        lines = inspect(read_source())
    except (ValueError, OSError, csv.Error) as error:
        print(f"BLOCK: invalid evidence ({type(error).__name__})", file=sys.stderr)
        sys.exit(2)
    print(*lines, sep="\n")
    print("0/10 eligible for paper")
