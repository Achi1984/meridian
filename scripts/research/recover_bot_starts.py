"""Recover overdue workflow starts from main using only a fixed workflow allowlist."""
import json
import os
import subprocess
import time
from datetime import datetime

# Fib has its own demo-order schedule. Recovery only dispatches paper producers.
TARGETS = {
    "short-radar": 15,
    "btc-compound-paper": 60,
    "solana-insentos-shadow": 20,
    "hyperliquid-mm-shadow": 20,
}


def decision(runs, now, interval):
    if any(r["status"] != "completed" for r in runs):
        return "already queued or running"
    if runs:
        newest = max(datetime.fromisoformat(r["created_at"].replace("Z","+00:00")).timestamp() for r in runs)
        if now-newest < (interval+4)*60:
            return "recent start"
    return "dispatch"


def main():
    errors=[]
    for name, minutes in TARGETS.items():
        path=f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/workflows/{name}.yml"
        try:
            raw=subprocess.check_output(["gh","api",path+"/runs?branch=main&per_page=10"])
            action=decision(json.loads(raw)["workflow_runs"],time.time(),minutes)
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
