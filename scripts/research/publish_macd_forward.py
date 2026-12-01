"""Publish one prospective observation and its checkpoint as one GitHub commit."""
import base64
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

from macd_cross_paper import BAR, load_state, run

BRANCH = "paper-dashboard-data"
STATE = "btc-macd-forward-state.json"
REPORT = "btc-macd-forward.json"
FILES = (STATE, REPORT)


def api(*args, payload=None):
    cmd = ["gh", "api", *args]
    if payload is not None:
        cmd.extend(["--input", "-"])
    output = subprocess.run(cmd, input=json.dumps(payload) if payload else None,
                            text=True, capture_output=True, check=True)
    return json.loads(output.stdout)


def snapshot(repo):
    head = api(f"repos/{repo}/git/ref/heads/{BRANCH}")["object"]["sha"]
    tree_sha = api(f"repos/{repo}/git/commits/{head}")["tree"]["sha"]
    tree = api(f"repos/{repo}/git/trees/{tree_sha}")
    if tree.get("truncated") is not False:
        raise ValueError("incomplete dashboard tree")
    entries = {item["path"]: item for item in tree["tree"] if item["path"] in FILES}
    if entries and set(entries) != set(FILES):
        raise ValueError("incomplete MACD checkpoint/report pair")
    if any(item["mode"] != "100644" or item["type"] != "blob" for item in entries.values()):
        raise ValueError("unexpected MACD file type")
    return head, {name: item["sha"] for name, item in entries.items()}


def blob(repo, sha):
    result = api(f"repos/{repo}/git/blobs/{sha}")
    if result["encoding"] != "base64" or result["sha"] != sha:
        raise ValueError("invalid GitHub blob response")
    return base64.b64decode(result["content"])


def commit(repo, head, contents):
    mutation = """mutation($input:CreateCommitOnBranchInput!){
      createCommitOnBranch(input:$input){commit{oid}}}"""
    additions = [{"path": name, "contents": base64.b64encode(data).decode("ascii")}
                 for name, data in contents.items()]
    result = api("graphql", payload={"query": mutation, "variables": {"input": {
        "branch": {"repositoryNameWithOwner": repo, "branchName": BRANCH},
        "expectedHeadOid": head, "message": {"headline": "Update BTC MACD forward paper"},
        "fileChanges": {"additions": additions},
    }}})
    return result["data"]["createCommitOnBranch"]["commit"]["oid"]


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
