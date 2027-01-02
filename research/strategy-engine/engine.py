"""Offline cross-study audit. Run from this directory with Python 3.10+."""
import csv
import hashlib
import io
import json
import subprocess
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path


def checked(data, digest):
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("input drift")
    return data.decode()


def load():
    inputs = {}
    for name, src in json.loads(Path("sources.json").read_text()).items():
        local = Path("inputs") / name
        data = local.read_bytes() if local.exists() else subprocess.check_output(
            ["git", "show", src["sha"] + ":" + src["path"]])
        raw = checked(data, src["sha256"])
        inputs[name] = list(csv.DictReader(io.StringIO(raw))) if name.endswith(".csv") else raw
    return inputs


def overlap(groups, net):
    events = {(r["symbol"], r["start"]) for r in groups}
    variants = defaultdict(set)
    for r in net:
        key = r["cost"], r["mode"], r["delay"]
        event = r["symbol"], r["start"]
        if event in variants[key] or event not in events:
            raise ValueError("duplicate or unmatched event")
        variants[key].add(event)
    if len(events) != len(groups) or not variants or any(v != next(iter(variants.values())) for v in variants.values()):
        raise ValueError("inconsistent samples")
    unique = next(iter(variants.values()))
    return dict(btc_signals=len(events), qt_rows=len(net), variants=len(variants),
                shared_events=len(unique), by_year=dict(Counter(t[:4] for _, t in unique)))


def weeks(rows):
    seen = set()
    for r in rows:
        day = date.fromisoformat(r["week_end"])
        key = r["bp"], day
        if key in seen or day - date.fromisoformat(r["known_through"]) != timedelta(days=7):
            raise ValueError("invalid week")
        seen.add(key)
    return dict(rows=len(rows), distinct_weeks=len({d for _, d in seen}))


def forward(q):
    f = q["phases"]["forward"]
    if q["cutoff"] != min(q["journal_progress"].values()) or q["combined_return"] is not None:
        raise ValueError("inconsistent cutoff or pooled scenarios")
    return dict(cutoff=q["cutoff"], entries=f["entries"], affected=f["affected"],
                synchronized_pairs=q["exit_window"]["synchronized_pairs"],
                eligible_weeks=[w for w, v in q["forward_entry_weeks"].items()
                                if v["journal_week_complete"] and v["eligible_effect"] is not None])


def audit(data):
    pf = {cells[0]: cells for row in data["Ergebnisse.md"].splitlines()
          if row.startswith("| PF") for cells in [[v.strip() for v in row.strip("|").split("|")]]}
    wt = [r for r in data["ledger.csv"] if r["signal"] == "1"]
    if "exit_window" not in data["README.md"]:
        raise ValueError("QF protocol missing")
    return {
        "QT_BTC": overlap(data["groups.csv"], data["net.csv"]),
        "TTF": weeks(data["weights.csv"]),
        "WT": dict(signals=len(wt), utc_slots=len({r["utc"] for r in wt}),
                   markets=dict(Counter(r["market"] for r in wt))),
        "Guide": {k: dict(period=pf[k][1], triple=float(pf[k][6]), triple_ex3=float(pf[k][7]))
                  for k in ("PF182", "PF184")},
        "QF": forward(json.loads(Path("qf200.json").read_text())),
    }


if __name__ == "__main__":
    print(json.dumps(audit(load()), sort_keys=True, indent=2))
