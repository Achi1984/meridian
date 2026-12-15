"""Read a SHA-bound radar snapshot, including files too large for base64 metadata."""
import hashlib
import json
import os
import subprocess
from datetime import datetime
from pathlib import Path


def fetch(repo, run):
    api = f"repos/{repo}/contents"
    listing = json.loads(run([api + "?ref=paper-dashboard-data"]))
    if not any(item.get("name") == "short-radar.json" for item in listing):
        return None, "", "", ""
    commits = json.loads(run([f"repos/{repo}/commits?sha=paper-dashboard-data"
                              "&path=short-radar.json&per_page=1"]))
    commit = commits[0]
    revision = commit["sha"]
    metadata = json.loads(run([f"{api}/short-radar.json?ref={revision}"]))
    raw = run(["-H", "Accept: application/vnd.github.raw+json",
               f"{api}/short-radar.json?ref={revision}"])
    sha = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    if sha != metadata["sha"]:
        raise ValueError("radar content does not match Git blob SHA")
    if not isinstance(json.loads(raw), dict):
        raise ValueError("radar state must be an object")
    stamp = datetime.fromisoformat(commit["commit"]["committer"]["date"].replace("Z", "+00:00"))
    return raw, sha, str(int(stamp.timestamp() * 1000)), revision


def main():
    def run(args):
        return subprocess.check_output(["gh", "api", *args])

    raw, sha, published, revision = fetch(os.environ["GITHUB_REPOSITORY"], run)
    if raw is not None:
        Path("prior.json").write_bytes(raw)
    elif Path("prior.json").exists():
        raise ValueError("unexpected local prior without remote radar state")
    Path("prior.sha").write_text(sha)
    Path("prior-published-ms").write_text(published)
    Path("prior-commit-sha").write_text(revision)


if __name__ == "__main__":
    main()
