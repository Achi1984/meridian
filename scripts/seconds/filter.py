"""Issue 2288. Apply an entry-only blackout to immutable historical ledgers."""
import csv
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
NY = ZoneInfo("America/New_York")
WINDOWS = {"prior": ("2026-11-03", "2026-11-27"), "test": ("2026-11-27", "2026-12-21")}
HASHES = {
    "journal.csv": "5833cbbe76ad004fc3f17d1e2ab46af7e883ab4e8585b1ce846e546f084430c9",
    "trades.json": "af28ce4aaa9b3cd819bd1b22cad8933bffc66dcb120e59e8e3d6f375bbc36047",
}


def ledgers(folder):
    for name, digest in HASHES.items():
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"{name}: wrong ledger snapshot")
    with (folder / "journal.csv").open(newline="") as src:
        trades = list(csv.DictReader(src))
    pairs = json.loads((folder / "trades.json").read_text())
    for window in WINDOWS:
        for rule in sorted({t["rule"] for t in trades}):
            yield "lab170", window, rule, [
                t for t in trades if t["rule"] == rule and t["window"] == window
            ]
        for rule, rows in pairs[window].items():
            yield "lab175_pair", window, rule, rows
    for rule, rows in pairs["volume"].items():
        yield "lab175_volume", "test", rule, rows


def blocked(at, calendar):
    local = datetime.fromtimestamp(at / 1000, timezone.utc).astimezone(NY)
    day = local.date().isoformat()
    if day not in calendar:
        return False
    event_ms = int(local.replace(hour=8, minute=30, second=0, microsecond=0).timestamp()) * 1000
    return -900_000 <= at - event_ms <= 1_800_000


def evaluate(rows, start, end, calendar):
    full, excluded = [], []
    for row in rows:
        at = int(row["at"])
        day = datetime.fromtimestamp(at / 1000, timezone.utc).date().isoformat()
        gross, cost, funding, net = (float(row[k]) for k in ("gross", "cost", "funding", "net"))
        if not (start <= day < end and math.isfinite(net)
                and math.isclose(net, gross + funding - cost, abs_tol=1e-8)):
            raise ValueError("Invalid date or unreconciled net")
        full.append(net)
        if blocked(at, calendar):
            excluded.append(net)
    base, removed = math.fsum(full), math.fsum(excluded)
    return dict(start_utc=start, end_exclusive_utc=end,
                releases=sum(start <= day < end for day in calendar),
                trades=len(full), blocked=len(excluded), net=f"{base:.6f}",
                excluded_net=f"{removed:.6f}", filtered_net=f"{base-removed:.6f}",
                delta=f"{-removed if removed else 0:.6f}")


def v12_rows(path, calendar):
    if hashlib.sha256(path.read_bytes()).hexdigest() != '76d62fb865e4c5ff9de1d0d7c23202008551f890ab5f8a347849ed384eb37ae1':
        raise ValueError("V12 ledger mismatch")
    for rule, item in sorted(json.loads(path.read_text()).items()):
        trades = item.get("trades", [])
        if not trades:
            continue
        removed = []
        for t in trades:
            if not (t['signal_time'] <= t['entry_time'] <= t['exit_time'] and math.isfinite(t['net'])):
                raise ValueError("Invalid V12 trade")
            if blocked(t['entry_time'], calendar):
                removed.append(t)
        net = math.fsum(t['net'] for t in trades)
        missed = math.fsum(t['net'] for t in removed)
        yield dict(rule=rule, trades=len(trades), blocked=len(removed),
                   blocked_utc_ms='|'.join(str(t['entry_time']) for t in removed),
                   net=f"{net:.6f}", excluded_net=f"{missed:.6f}",
                   filtered_net=f"{net-missed:.6f}", delta=f"{-missed if missed else 0:.6f}")


def main(folder):
    with (HERE / "calendar.csv").open(newline="") as src:
        calendar = {r["day"] for r in csv.DictReader(src) if r["kind"] in {"CPI", "NFP"}}
    results = [dict(lab=lab, window=w, rule=rule, **evaluate(rows, *WINDOWS[w], calendar))
               for lab, w, rule, rows in ledgers(folder)]
    if {r["releases"] for r in results} != {2}:
        raise ValueError("Incomplete calendar for ledger windows")
    with (HERE / "filter.csv").open("w", newline="") as dest:
        writer = csv.DictWriter(dest, fieldnames=list(results[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    extra = list(v12_rows(folder / "v12.json", calendar))
    with (HERE / "filter_v12.csv").open("w", newline="") as dest:
        writer = csv.DictWriter(dest, fieldnames=list(extra[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(extra)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
