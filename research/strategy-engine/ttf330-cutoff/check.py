"""#3961. Offline index audit only. Run from this directory."""
import csv
import hashlib
import json
import sys
from contextlib import chdir
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "input"
DAY = timedelta(days=1)
WEEK = 7 * DAY
PATHS = (7, 21)


def verify():
    for line in (ROOT / "sources.sha256").read_text().splitlines():
        digest, name = line.split()
        if hashlib.sha256((DATA / name).read_bytes()).hexdigest() != digest:
            raise ValueError(name)


def rows(name):
    with (DATA / name).open() as f:
        return list(csv.DictReader(f))


def unique(items, key):
    out = {}
    for item in items:
        k = key(item)
        if k in out:
            raise ValueError(f"duplicate {k}")
        out[k] = item
    return out


def calendar():
    # ISO week 1 sometimes starts in December. Select actual Mondays in year.
    return [d for year in (2024, 2025, 2026)
            for i in range(335)
            if (d := date(year, 1, 1) + i * DAY).weekday() == 0
            and d + WEEK <= date(year, 12, 1)]


def marks(row, d):
    a, b = (date.fromisoformat(row[k]) for k in ("start_mark", "end_mark"))
    if d-a not in (3*DAY, 4*DAY) or d+WEEK-b not in (3*DAY, 4*DAY):
        raise ValueError("mark outside historical range")
    return b


def dates(row):
    end = date.fromisoformat(row["week_end"])
    known = date.fromisoformat(row["known_through"])
    if end.weekday() != 6 or end-known != WEEK:
        raise ValueError("wrong cutoff")
    return int(row["bp"]), known + DAY


def reference(days):
    market = unique(rows("market330.csv"), lambda r: date.fromisoformat(r["week"]))
    etf = unique(rows("re134.csv"), lambda r: date.fromisoformat(r["monday"]))
    nav = unique(rows("nav.csv"), lambda r: date.fromisoformat(r["day"]))
    if list(market) != days or len(days) != 141:
        raise ValueError("market calendar")
    result = {}
    for d in days:
        if not all(d+i*DAY in nav for i in range(-1, 7)):
            raise ValueError("daily gap")
        if d-WEEK in market and marks(etf[d-WEEK], d-WEEK) != date.fromisoformat(etf[d]["start_mark"]):
            raise ValueError("discontinuous marks")
        marks(etf[d], d)
        for bp, suffix, field in [(7, "", "base"), (21, "3", "stress")]:
            result[bp, d] = [
                float(nav[d+6*DAY][str(bp)]) / float(nav[d-DAY][str(bp)]) - 1,
                float(market[d]["ALGO"+suffix]), float(market[d]["WLD"+suffix]),
                float(etf[d][field])]
    return result


def boundary(starts):
    # Independent UTC comparison against raw trade times. No PnL summation.
    trades = [(r["name"], int(r["start"]), int(r["end"]))
              for r in rows("entries.csv") if r["name"] in ("A120", "WLD")]
    market = {date.fromisoformat(r["week"]): r for r in rows("market330.csv")}
    out = []
    for d in starts:
        t = int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp())
        active = sorted({"ALGO" if name == "A120" else name
                         for name, a, b in trades if a < t <= b})
        if "+".join(active) != market[d]["open_start"] or market[d-WEEK]["open_end"] != market[d]["open_start"]:
            raise ValueError(f"carry {d}")
        out.append(dict(start=str(d), carried=active,
                        exits_at_cut=sum(b == t for _, a, b in trades),
                        entries_at_cut=sum(a == t for _, a, b in trades)))
    return out


def capture(portfolio, audit, cut=None):
    """Trace both original call sites. Replace solver and wealth calculation."""
    trace = {"comparison": [], "export": []}
    read = pd.read_csv

    def load(name, **kwargs):
        df = read(DATA / name, **kwargs)
        if cut is not None:
            cols = {"market330.csv": ["ALGO", "WLD", "ALGO3", "WLD3"],
                    "re134.csv": ["base", "stress"], "nav.csv": ["7", "21"]}[name]
            mask = df.index >= pd.Timestamp(cut)
            if name == "nav.csv":
                df.loc[mask, cols] *= 1 + np.arange(1, mask.sum()+1)[:, None] / 10000
            else:
                df.loc[mask, cols] += 0.125
        return df

    def record(label):
        def sample(x):
            if x.shape[1] == 4:
                trace[label].append(x.copy())
            return np.zeros(x.shape[1])
        return sample

    with (patch.object(pd, "read_csv", load),
          patch.object(audit, "kelly", record("comparison")),
          patch.object(portfolio, "kelly", record("export")),
          patch.object(audit, "allocate", return_value={}),
          patch.object(pd.DataFrame, "to_csv"),
          patch.object(Path, "write_text")):
        portfolio.main()
    for samples in trace.values():
        if len(samples) != 126:
            raise ValueError("missing call")
    return trace


def check_window(sample, expected):
    if sample.shape != (26, 4) or not np.isfinite(sample).all():
        raise ValueError("window")
    np.testing.assert_allclose(sample, expected, rtol=0, atol=2e-15)


def evaluation(days):
    available = set(days)
    return [d for d in days if (d-26*WEEK).year == d.year
            and all(d-k*WEEK in available for k in range(1, 27))]


def run():
    verify()
    sys.path.insert(0, str(DATA))
    import portfolio
    import audit
    import legs330
    with chdir(DATA):
        regenerated = list(legs330.weekly())
    if [{k: str(v) for k, v in r.items()} for r in regenerated] != rows("market330.csv"):
        raise ValueError("ledger aggregation")
    days = calendar()
    ref = reference(days)
    starts = evaluation(days)
    keys = [(bp, d) for bp in PATHS for d in starts]
    if len(starts) != 63 or list(unique(rows("weights.csv"), dates)) != keys:
        raise ValueError("weight dates")
    edges = boundary(starts)
    base = capture(portfolio, audit)
    controls = 0
    for d in starts:
        changed = capture(portfolio, audit, d)
        for bp in PATHS:
            i = keys.index((bp, d))
            expected = [ref[bp, d-k*WEEK] for k in range(26, 0, -1)]
            for label, series in base.items():
                check_window(series[i], expected)
                np.testing.assert_array_equal(series[i], changed[label][i])
                if d+WEEK in starts:
                    # Positive control: next estimate must see all four changes.
                    if not (series[i+1][-1] != changed[label][i+1][-1]).all():
                        raise ValueError("ineffective perturbation")
                    controls += 1
    return dict(issue=3961, diagnostics=1, failed_calendar_prototypes=1, new_rules=0, distinct_starts=len(starts),
                cost_paths_bp=PATHS, matching_rows=len(keys), sites=list(base),
                unchanged_matrices=len(keys)*len(base), positive_controls=controls,
                by_year={y: [str(min(ds)), str(max(ds)), len(ds)]
                         for y in range(2024, 2027)
                         if (ds := [d for d in starts if d.year == y])},
                carried_starts=sum(bool(e["carried"]) for e in edges),
                entry_at_cut=sum(e["entries_at_cut"] for e in edges),
                exit_at_cut=sum(e["exits_at_cut"] for e in edges),
                exact_events=[e for e in edges if e["exits_at_cut"] or e["entries_at_cut"]])


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
