"""Publish the separate prospective carry book journal and report with CAS."""
import datetime
import hashlib
import json
import os
import subprocess
import time

from paper_dashboard_git import BRANCH, api, blob, commit_files
import btc_carry_book_observer as observer
from okx_rejection_paper import read

JOURNAL = "btc-carry-book-observer-journal.json"
REPORT = "btc-carry-book-observer-report.json"
RECOVERY_END = observer.carry.END + 32 * observer.carry.HOUR
JOB_BUDGET = 24 * 60_000


def git_blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def snapshot(repo):
    head = api(f"repos/{repo}/git/ref/heads/{BRANCH}")["object"]["sha"]
    tree_sha = api(f"repos/{repo}/git/commits/{head}")["tree"]["sha"]
    tree = api(f"repos/{repo}/git/trees/{tree_sha}")
    if tree.get("truncated") is not False:
        raise ValueError("incomplete dashboard tree")
    entries = {item["path"]: item for item in tree["tree"] if item["path"] in (JOURNAL, REPORT)}
    source = {}
    for path in (JOURNAL, REPORT):
        item = entries.get(path)
        history = api(f"repos/{repo}/commits?sha={head}&path={path}&per_page=1")
        if bool(item) != bool(history):
            raise ValueError("observer publication history lost: " + path)
        if item and (item["type"] != "blob" or item["mode"] != "100644"):
            raise ValueError("unexpected observer file type: " + path)
        source[path] = {"blob": item["sha"] if item else None,
                        "revision": history[0]["sha"] if history else None}
    if bool(entries.get(JOURNAL)) != bool(entries.get(REPORT)):
        raise ValueError("incomplete observer publication")
    return head, source


def restore(repo):
    head, source = snapshot(repo)
    if source[JOURNAL]["blob"] is None:
        journal = observer.new_journal(now_ms())
        journal["references"] = {}
    else:
        data = blob(repo, source[JOURNAL]["blob"])
        if git_blob(data) != source[JOURNAL]["blob"]:
            raise ValueError("observer journal blob mismatch")
        journal = json.loads(data)
        observer.validate(journal)
    return head, source, journal


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def publish(repo, head, source, journal):
    refs = {int(key): value for key, value in journal.get("references", {}).items()}
    contents = {JOURNAL: encode(journal), REPORT: encode(observer.report(journal, refs))}
    targets = {path: git_blob(data) for path, data in contents.items()}
    for attempt in range(5):
        latest, current = snapshot(repo)
        if all(current[path]["blob"] == targets[path] for path in targets):
            return latest, current
        if current != source:
            raise ValueError("observer changed since restore; refusing to overwrite")
        try:
            commit_files(repo, latest, contents, "Update prospective BTC carry book observer")
            actual_head, actual = snapshot(repo)
            if not all(actual[path]["blob"] == targets[path] for path in targets):
                raise ValueError("observer publication not present after commit")
            return actual_head, actual
        except subprocess.CalledProcessError:
            if attempt == 4:
                raise
    raise RuntimeError("observer publication failed")


def now_ms():
    return int(time.time() * 1000)


def dispatch_window_open(now):
    if not observer.carry.START - 16 * observer.carry.HOUR <= now < RECOVERY_END - JOB_BUDGET:
        return False
    instant = datetime.datetime.fromtimestamp(now / 1000, datetime.timezone.utc)
    if not ((instant.month == 11 and instant.day >= 29) or
            (instant.month == 12 and instant.day <= 30)):
        return False
    elapsed_ms = instant.minute * 60_000 + instant.second * 1000 + instant.microsecond // 1000
    return any(
        instant.hour == hour and start_minute * 60_000 <= elapsed_ms < (start_minute + 10) * 60_000
        for hours, start_minute in (((0, 8, 16), 42), ((2, 10, 18), 2))
        for hour in hours
    )


def run(repo, event_name=None):
    now = now_ms()
    if not observer.carry.START - 16 * observer.carry.HOUR <= now < RECOVERY_END - JOB_BUDGET:
        print("Outside the BTC carry observer and recovery window; no calls made.")
        return
    if event_name == "workflow_dispatch" and not dispatch_window_open(now):
        print("Outside the BTC carry dispatcher window; no calls made.")
        return
    head, source, journal = restore(repo)
    if (journal["slots"] and journal["slots"][-1]["slot"] == observer.carry.END + observer.carry.HOUR
            and all(str(record["slot"]) in journal.get("references", {}) for record in journal["slots"])):
        print("BTC carry observer is fully reconciled; no publication or history refresh needed.")
        return
    # Persist the immutable forward start and tolerances before any collection.
    head, source = publish(repo, head, source, journal)
    if journal["armedAt"] is None:
        journal["armedAt"] = now_ms()
        head, source = publish(repo, head, source, journal)
    observer.advance(journal, now_ms())
    head, source = publish(repo, head, source, journal)
    next_slot = journal["start"] + len(journal["slots"]) * observer.carry.PERIOD
    delay = next_slot - now_ms()
    if next_slot <= observer.carry.END + observer.carry.HOUR and 0 < delay <= 20 * 60_000:
        time.sleep(delay / 1000)
        observer.advance(journal, now_ms())
        head, source = publish(repo, head, source, journal)
    elif next_slot <= observer.carry.END + observer.carry.HOUR and delay <= 0:
        observer.advance(journal, now_ms())
        head, source = publish(repo, head, source, journal)
    # Quote collection/publication never depends on historical retrieval succeeding.
    saved = journal.setdefault("references", {})
    reference_now = now_ms()
    due = any(record["slot"] + observer.carry.HOUR <= reference_now
              and str(record["slot"]) not in saved for record in journal["slots"])
    if due:
        try:
            refs = observer.references(reference_now, read)
        except Exception as exc:
            print("Reference refresh unavailable; observations already published:", exc)
            refs = None
    else:
        refs = None
    if refs is not None:
        for slot, ref in refs.items():
            if slot < journal["start"] or slot > observer.carry.END + observer.carry.HOUR:
                continue
            key = str(slot)
            if key in saved and saved[key] != ref:
                raise ValueError("frozen reference changed")
            saved[key] = ref
        head, source = publish(repo, head, source, journal)
    result = observer.report(journal, {int(k): v for k, v in journal.get("references", {}).items()})
    print(json.dumps(result, indent=2, allow_nan=False))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as file:
            file.write("\n## Prospective BTC carry public books (not fills)\n\n```json\n")
            json.dump(result, file, indent=2, allow_nan=False)
            file.write("\n```\n")


def main():
    run(os.environ["GITHUB_REPOSITORY"], os.environ.get("GITHUB_EVENT_NAME"))


if __name__ == "__main__":
    main()
