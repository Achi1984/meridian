"""Publish one prospective observation and its checkpoint as one GitHub commit."""
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

from macd_cross_paper import BAR, load_state, run
from paper_dashboard_git import BRANCH, api, blob, commit_files

STATE = "btc-macd-forward-state.json"
REPORT = "btc-macd-forward.json"
FILES = (STATE, REPORT)


def snapshot(repo, files=FILES):
    head = api(f"repos/{repo}/git/ref/heads/{BRANCH}")["object"]["sha"]
    tree_sha = api(f"repos/{repo}/git/commits/{head}")["tree"]["sha"]
    tree = api(f"repos/{repo}/git/trees/{tree_sha}")
    if tree.get("truncated") is not False:
        raise ValueError("incomplete dashboard tree")
    entries = {item["path"]: item for item in tree["tree"] if item["path"] in files}
    if entries and set(entries) != set(files):
        raise ValueError("incomplete MACD checkpoint/report pair")
    if any(item["mode"] != "100644" or item["type"] != "blob" for item in entries.values()):
        raise ValueError("unexpected MACD file type")
    return head, {name: item["sha"] for name, item in entries.items()}


def commit(repo, head, contents):
    return commit_files(repo, head, contents, "Update BTC MACD forward paper")


def publish(repo):
    head, hashes = snapshot(repo)
    now = int(time.time() * 1000)
    end = now // BAR * BAR
    with tempfile.TemporaryDirectory() as temp:
        state_path = Path(temp) / STATE
        if hashes:
            state_path.write_bytes(blob(repo, hashes[STATE]))
            prior = load_state(state_path)
            previous_report = json.loads(blob(repo, hashes[REPORT]))
            if (previous_report.get("forwardStart") != prior["forwardStart"] or
                    previous_report.get("lastObservationAt") != prior["lastObservationAt"]):
                raise ValueError("dashboard and checkpoint provenance differ")
            saved = prior.get("terminalReport")
            if saved is not None or prior["lastObservedEnd"] == end:
                return "already published"
        elif api(f"repos/{repo}/commits?sha={head}&path={STATE}&per_page=1"):
            raise ValueError("previous cohort lost its checkpoint")
        report = run(state_path, end)
        if not state_path.exists():
            raise ValueError("no forward observation admitted: " + report["status"])
        report["asOf"] = report["lastObservationAt"]
        if report["status"] == "missed_observation_window":
            report["asOf"] = max(report["asOf"], report["requestedEndExclusive"])
        contents = {STATE: state_path.read_bytes(),
                    REPORT: (json.dumps(report, allow_nan=False) + "\n").encode()}

    # Other strategies advance the same branch. Retain the original observation
    # and retry only if neither of this runner's two files changed.
    for attempt in range(5):
        try:
            return commit(repo, head, contents)
        except subprocess.CalledProcessError:
            latest, current = snapshot(repo)
            if latest == head or current != hashes or attempt == 4:
                raise
            head = latest
    raise AssertionError("unreachable")


if __name__ == "__main__":
    print(publish(os.environ["GITHUB_REPOSITORY"]))
