"""Rebuild the public closed-trade extract from pinned local Git objects."""
import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INVENTORY = ROOT / "research/paper-inventory-2026-12-30"
PAPER = "bb7e6796032b8518ccc7fa0f5462fa855d70a76e"
ALGO = {"v12-algo-120": "algo-120/V12.61", "v12-algo-240": "algo-240/V12.67"}
WLD = "wld-breakout-forward/baseline"


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True)


def sources():
    refs = dict(line.split() for line in (INVENTORY / "refs.txt").read_text().splitlines())
    for name in ALGO:
        revision = refs[name]
        paths = git("ls-tree", "-r", "--name-only", revision, "events/").splitlines()
        for path in sorted(paths):
            if path.endswith(".json"):
                for event in json.loads(git("show", f"{revision}:{path}")):
                    if event["action"] == "exit":
                        yield name, path, event
    ledger = json.loads(git("show", f"{PAPER}:wld-breakout-forward.json"))
    for index, trade in enumerate(ledger["accounts"]["baseline"]["ledger"]):
        yield "wld", f"accounts.baseline.ledger[{index}]", trade


def funding(value):
    # The original JSON uses both 0 and 0.0. Preserve every nonzero amount.
    if type(value) not in (int, float):
        raise ValueError("Unexpected funding value")
    return 0 if value == 0 else value


def write(source, output):
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["strategy_id", "source", "exit_ms", "gross", "funding_paid",
                     "entry_fee", "exit_fee", "fees", "slippage", "net"])
    for name, path, event in source:
        if name == "wld":
            writer.writerow([WLD, path, event["exit_bar_ms"], event["gross"],
                             funding(event["funding_paid"]), "", "", event["fees"],
                             event["slippage"], event["net"]])
        else:
            writer.writerow([ALGO[name], path, event["exit_time"], event["gross"],
                             funding(event["funding"]), event["entry_fee"], event["exit_fee"],
                             "", "", event["net"]])


if __name__ == "__main__":
    write(sources(), sys.stdout)
