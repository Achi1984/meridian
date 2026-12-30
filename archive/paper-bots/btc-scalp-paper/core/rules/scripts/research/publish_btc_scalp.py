"""Publish the BTC scalp replay against the exact cohort journal it restored."""
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

from paper_dashboard_git import BRANCH, api, blob, commit_files

REPORT = "btc-scalp-paper.json"
PRIOR = Path("prior-scalp.json")
SOURCE = Path("scalp-publication-source.json")
OUTPUT = Path("replay.json")


def git_blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def snapshot(repo):
    head = api(f"repos/{repo}/git/ref/heads/{BRANCH}")["object"]["sha"]
    tree_sha = api(f"repos/{repo}/git/commits/{head}")["tree"]["sha"]
    tree = api(f"repos/{repo}/git/trees/{tree_sha}")
    if tree.get("truncated") is not False:
        raise ValueError("incomplete dashboard tree")
    item = next((entry for entry in tree["tree"] if entry["path"] == REPORT), None)
    if item and (item["type"] != "blob" or item["mode"] != "100644"):
        raise ValueError("unexpected BTC scalp report file type")
    history = api(f"repos/{repo}/commits?sha={head}&path={REPORT}&per_page=1")
    if item is None and history:
        raise ValueError("existing BTC scalp cohort lost its published journal")
    if item and not history:
        raise ValueError("missing BTC scalp report history")
    return head, {"blob": item["sha"] if item else None,
                  "revision": history[0]["sha"] if history else None}


def cohort_cursor(data):
    journal = json.loads(data)
    if not isinstance(journal, dict) or any(type(journal.get(key)) is not int
                                            for key in ("start", "cursor")):
        raise ValueError("invalid BTC scalp cohort journal")
    return journal["start"], journal["cursor"]


def restore(repo):
    _, source = snapshot(repo)
    if source["blob"] is None:
        if PRIOR.exists():
            raise ValueError("unexpected local journal for initial BTC scalp cohort")
    else:
        data = blob(repo, source["blob"])
        if git_blob(data) != source["blob"]:
            raise ValueError("restored journal does not match the pinned blob")
        cohort_cursor(data)
        PRIOR.write_bytes(data)
    SOURCE.write_text(json.dumps(source))


def publish(repo):
    source = json.loads(SOURCE.read_bytes())
    prior = PRIOR.read_bytes() if PRIOR.exists() else None
    if (git_blob(prior) if prior is not None else None) != source["blob"]:
        raise ValueError("local replay input differs from the restored journal")
    data = OUTPUT.read_bytes()
    start, cursor = cohort_cursor(data)
    if prior is not None:
        previous_start, previous_cursor = cohort_cursor(prior)
        if start != previous_start or cursor < previous_cursor:
            raise ValueError("replay does not continue the restored BTC scalp cohort")
    target = git_blob(data)
    head, current = snapshot(repo)
    for attempt in range(5):
        if current["blob"] == target:
            return "already published"
        if current != source:
            raise ValueError("BTC scalp cohort changed during replay")
        try:
            return commit_files(repo, head, {REPORT: data}, "Update BTC scalp paper report")
        except subprocess.CalledProcessError:
            latest, current = snapshot(repo)
            if current["blob"] == target:
                return "already published"
            if current != source:
                raise ValueError("BTC scalp cohort changed during publication")
            if latest == head or attempt == 4:
                raise
            head = latest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("restore", "publish"))
    action = parser.parse_args().action
    repository = os.environ["GITHUB_REPOSITORY"]
    if action == "restore":
        restore(repository)
    else:
        print(publish(repository))
