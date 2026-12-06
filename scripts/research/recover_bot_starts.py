"""Recover overdue workflow starts from main using only a fixed workflow allowlist."""
import json
import os
import subprocess
import time
from datetime import datetime, timezone

# Fib has its own demo-order schedule. Recovery only dispatches paper producers.
TARGETS = {
    "short-radar": 15,
    "btc-compound-paper": 60,
    "solana-insentos-shadow": 20,
    "hyperliquid-mm-shadow": 20,
    "btc-range-trap": 720,
}


def decision(runs, now, interval):
    if any(r["status"] != "completed" for r in runs):
        return "already queued or running"
    if runs:
        newest = max(datetime.fromisoformat(r["created_at"].replace("Z","+00:00")).timestamp() for r in runs)
        if now-newest < (interval+4)*60:
            return "recent start"
    return "dispatch"


def range_slot(now):
    """Match the two UTC workflow slots during the frozen December 2026 study."""
    first = datetime(2026, 12, 6, 6, 21, tzinfo=timezone.utc).timestamp()
    end = datetime(2026, 12, 21, tzinfo=timezone.utc).timestamp()
    if not first <= now < end:
        return None
    half_day = 12 * 3600
    return first + ((now-first) // half_day) * half_day


def range_action(runs, now, slot):
    if any(run["status"] != "completed" for run in runs):
        return "already queued or running"
    starts = [(datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")).timestamp(),
               r["conclusion"]) for r in runs]
    if any(at >= slot and conclusion == "success" for at, conclusion in starts):
        return "slot observed"
    if now < slot + 4*60 or any(at >= slot and now-at < 15*60 for at, _ in starts):
        return "waiting for scheduled start or retry"
    return "dispatch"


def main():
    errors=[]
    for name, minutes in TARGETS.items():
        path=f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/workflows/{name}.yml"
        now = time.time()
        slot = range_slot(now) if name == "btc-range-trap" else None
        if name == "btc-range-trap" and slot is None:
            continue
        try:
            raw=subprocess.check_output(["gh","api",path+"/runs?branch=main&per_page=10"])
            runs = json.loads(raw)["workflow_runs"]
            action = range_action(runs, now, slot) if slot is not None else decision(runs, now, minutes)
            print(name,action,flush=True)
            if action=="dispatch":
                subprocess.run(["gh","api","-X","POST",path+"/dispatches","-f","ref=main"],check=True)
        except (KeyError,ValueError,subprocess.CalledProcessError) as exc:
            errors.append(name)
            print(name,type(exc).__name__)
    if errors:
        raise SystemExit("Recovery incomplete: "+", ".join(errors))


if __name__=="__main__":
    main()
