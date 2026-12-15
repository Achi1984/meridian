"""Publish create-only confirmed WLD candle windows and advance their delivery cursor."""
import base64
import hashlib
import json
import os
import subprocess
import time

from wld_gate_run import HALF_HOUR, SYMBOL, completed_bars

BRANCH = "paper-dashboard-data"
PREFIX = "wld-model-packets"
# The paired Cubrik observers already received this signal close at admission.
ADMISSION_CLOSE = 1797015600000
WINDOW = 49


def encode(value):
    return json.dumps(value, separators=(",", ":"), allow_nan=False).encode()


def packet(bars):
    if len(bars) != WINDOW or any(b[0] != bars[0][0] + i * HALF_HOUR for i, b in enumerate(bars)):
        raise ValueError("Incomplete WLD packet")
    return dict(inst=SYMBOL, bar="30m", signalClose=bars[-1][0] + HALF_HOUR, bars=bars,
                sha256=hashlib.sha256(encode(bars)).hexdigest())


class Archive:
    def __init__(self, repository):
        self.api = f"repos/{repository}/contents/{PREFIX}"

    def get(self, name):
        result = subprocess.run(["gh", "api", f"{self.api}/{name}?ref={BRANCH}"],
                                capture_output=True, text=True)
        if result.returncode:
            if "HTTP 404" in result.stderr:
                return None, None
            raise RuntimeError(result.stderr)
        metadata = json.loads(result.stdout)
        return json.loads(base64.b64decode(metadata["content"])), metadata["sha"]

    def put(self, name, value, prior_sha=None):
        data = dict(branch=BRANCH, message=f"Publish WLD model input {name}",
                    content=base64.b64encode(encode(value) + b"\n").decode())
        if prior_sha is not None:
            data["sha"] = prior_sha
        # Multiple paper producers commit to this branch. GitHub may reject
        # a write when another file advances HEAD during the Contents API call.
        for attempt in range(5):
            result = subprocess.run(["gh", "api", "-X", "PUT", f"{self.api}/{name}", "--input", "-"],
                                    input=encode(data), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            if result.returncode == 0:
                return
            if b"HTTP 409" not in result.stderr or attempt == 4:
                raise RuntimeError(result.stderr.decode())
            current, current_sha = self.get(name)
            if current == value:
                return
            if current_sha != prior_sha:
                raise ValueError(f"WLD archive file changed during publication: {name}")
            time.sleep(2 ** attempt)


def publish(archive, now):
    cursor, cursor_sha = archive.get("latest.json")
    previous = ADMISSION_CLOSE if cursor is None else cursor["signalClose"]
    end = int(now) // HALF_HOUR * HALF_HOUR
    if previous % HALF_HOUR or not ADMISSION_CLOSE <= previous <= end:
        raise ValueError("Invalid WLD archive cursor")
    if previous == end and cursor is not None:
        return
    first = previous if cursor is None else previous + HALF_HOUR
    bars = completed_bars(first - WINDOW * HALF_HOUR, end)
    for i in range((end - first) // HALF_HOUR + 1):
        item = packet(bars[i:i+WINDOW])
        close = first + i * HALF_HOUR
        if item["signalClose"] != close:
            raise ValueError("Mismatched WLD signal time")
        name = f"{close}.json"
        stored, _ = archive.get(name)
        if stored is None:
            archive.put(name, item)
        elif stored != item:
            raise ValueError(f"WLD candle revision conflicts with immutable {name}")
    archive.put("latest.json", dict(signalClose=end, sha256=item["sha256"],
                                    path=f"{PREFIX}/{end}.json"), cursor_sha)


if __name__ == "__main__":
    publish(Archive(os.environ["GITHUB_REPOSITORY"]), time.time_ns() // 1_000_000)
