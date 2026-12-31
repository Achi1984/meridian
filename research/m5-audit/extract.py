#!/usr/bin/env python3
"""Zieht die Rohdaten für ALGO 120/240 und WLD aus den fixierten Git-Ständen der Inventur
(research/paper-inventory-2026-12-30/refs.txt, README.md) und legt kompakte Fixtures in data/ ab.

Nur lesend (git show / ls-tree). Aufruf:  python3 -I extract.py [--repo PFAD]
Fehlende Objekte vorher holen:  git fetch --no-tags --depth=1 origin <sha>
"""
import argparse, hashlib, json, subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
INV = HERE.parent / "paper-inventory-2026-12-30"
PAPER_COMMIT = "bb7e6796032b8518ccc7fa0f5462fa855d70a76e"  # paper-dashboard-data laut Inventur-README
EXIT_KEYS = ("at", "exit_time", "entry", "price", "qty", "gross", "entry_fee", "exit_fee", "funding", "net")


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True)


def refs():
    return dict(line.split() for line in (INV / "refs.txt").read_text().splitlines() if line.strip())


def algo(repo, name, commit):
    state_text = git(repo, "show", f"{commit}:state.json")
    state = json.loads(state_text)
    files = sorted(f for f in git(repo, "ls-tree", "-r", "--name-only", commit).split() if f.startswith("events/"))
    events, blobs = [], {"state.json": git(repo, "rev-parse", f"{commit}:state.json").strip()}
    for f in files:
        blobs[f] = git(repo, "rev-parse", f"{commit}:{f}").strip()
        events += [dict(e, _file=f) for e in json.loads(git(repo, "show", f"{commit}:{f}"))]
    exits = []
    for e in events:
        if e["action"] != "exit":
            continue
        row = {k: e[k] for k in EXIT_KEYS}
        alt = (e.get("alternatives") or {}).get("fixed")
        if alt:
            row["stress_fixed"] = alt["stress"]
        exits.append(row)
    return {
        "source": f"v12-{name}@{commit}", "commit": commit, "blobs": blobs,
        "state": {k: state[k] for k in ("market", "minutes", "version", "start", "observed_until", "initial",
                                          "closed", "net", "equity", "position")},
        "entries": sum(e["action"] == "entry" for e in events),
        "exits": exits,
    }


def wld(repo):
    text = git(repo, "show", f"{PAPER_COMMIT}:wld-breakout-forward.json")
    d = json.loads(text)
    gate = json.loads(git(repo, "show", f"{PAPER_COMMIT}:wld-gate-60d.json"))
    b = d["accounts"]["baseline"]
    return {
        "source": f"paper-dashboard-data@{PAPER_COMMIT}:wld-breakout-forward.json",
        "sha256": hashlib.sha256(text.encode()).hexdigest(),
        "rules": d["rules"],
        "admitted_ms": d["admitted_ms"], "start_ms": d["start_ms"], "next_ms": d["next_ms"],
        "observed_ms": d["observed_ms"], "forward_bars": d["forward_bars"], "catchup_bars": d["catchup_bars"],
        "signals": d["signals"],
        "summary": {k: v for k, v in b.items() if not isinstance(v, (list, dict))},
        "ledger": b["ledger"],
        "gate60d": {"source": f"paper-dashboard-data@{PAPER_COMMIT}:wld-gate-60d.json",
                    "period": [gate["market_data"]["period_start_utc"], gate["market_data"]["period_end_utc_exclusive"]],
                    "baseline": {k: v for k, v in gate["accounts"]["baseline"].items() if not isinstance(v, (list, dict))}},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(HERE.parent.parent))
    repo = ap.parse_args().repo
    r = refs()
    out = HERE / "data"
    out.mkdir(exist_ok=True)
    for name in ("algo-120", "algo-240"):
        (out / f"{name}.json").write_text(json.dumps(algo(repo, name, r[f"v12-{name}"]), indent=1, sort_keys=True) + "\n")
    (out / "wld-baseline.json").write_text(json.dumps(wld(repo), indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
