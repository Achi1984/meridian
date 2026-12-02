"""Collect and atomically publish discovery state and its bounded public view."""
import json
import os
import subprocess
from datetime import datetime, timezone

from paper_dashboard_git import BRANCH, api, blob, commit_files
from spot_discovery import Client, build, collect, intervals, parse

STATE = "spot-discovery-state.json"
REPORT = "spot-discovery.json"
MAX_REPORT_BYTES = 900_000


def snapshot(repo):
    head = api(f"repos/{repo}/git/ref/heads/{BRANCH}")["object"]["sha"]
    tree_id = api(f"repos/{repo}/git/commits/{head}")["tree"]["sha"]
    tree = api(f"repos/{repo}/git/trees/{tree_id}")
    if tree.get("truncated") is not False:
        raise ValueError("incomplete dashboard tree")
    entries = {item["path"]: item for item in tree["tree"] if item["path"] in (STATE, REPORT)}
    for item in entries.values():
        if item["type"] != "blob" or item["mode"] != "100644":
            raise ValueError("invalid discovery file")
    if (STATE in entries) != (REPORT in entries):
        raise ValueError("discovery state/report mismatch")
    if STATE not in entries:
        for path in (STATE, REPORT):
            if api(f"repos/{repo}/commits?sha={head}&path={path}&per_page=1"):
                raise ValueError("previous discovery publication is missing")
        return head, None, None
    data = blob(repo, entries[STATE]["sha"])
    state = json.loads(data)
    if (state.get("schemaVersion") != 1 or not isinstance(state.get("assets"), dict)
            or not isinstance(state.get("signals"), list) or "baselineAt" not in state
            or parse(state.get("updatedAt")) is None):
        raise ValueError("invalid discovery state")
    return head, (entries[STATE]["sha"], entries[REPORT]["sha"]), state


def encoded(value):
    return (json.dumps(value, separators=(",", ":"), ensure_ascii=True, allow_nan=False) + "\n").encode()


def run(repo):
    head, source, state = snapshot(repo)
    client = Client()
    rows, coverage = collect(client)
    observations = intervals(client, rows)
    now = datetime.now(timezone.utc)
    if state and parse(state["updatedAt"]) >= now:
        raise ValueError("state timestamp is not older than this scan")
    report, state = build(rows, coverage, observations, state, now)
    state["updatedAt"] = now.isoformat().replace("+00:00", "Z")
    public = encoded(report)
    if len(public) > MAX_REPORT_BYTES:
        raise ValueError("public snapshot exceeds safe contents API limit")
    data = {REPORT: public, STATE: encoded(state)}
    for attempt in range(5):
        try:
            return commit_files(repo, head, data, "Update cross-chain discovery snapshot")
        except subprocess.CalledProcessError:
            latest, current, _ = snapshot(repo)
            if current != source:
                raise ValueError("discovery state changed during collection")
            if latest == head or attempt == 4:
                raise
            head = latest


if __name__ == "__main__":
    print(run(os.environ["GITHUB_REPOSITORY"]))
