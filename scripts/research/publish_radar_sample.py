"""Publish a prepared radar Contents API request despite unrelated branch writes."""
import json
import subprocess
import sys
import time


def publish(endpoint, payload):
    request = json.loads(payload)
    branch = request["branch"]
    expected = request.get("sha", "")
    directory, filename = endpoint.rsplit("/", 1)
    for attempt in range(4):
        result = subprocess.run(
            ["gh", "api", "-X", "PUT", endpoint, "--input", "-"],
            input=payload, capture_output=True, text=True,
        )
        if result.returncode == 0:
            return result.stdout
        if "(HTTP 409)" not in result.stderr or attempt == 3:
            raise RuntimeError(result.stderr.strip() or "Radar publication failed")
        # Other dashboard files share the branch. Keep the original file lease.
        listing = subprocess.check_output(
            ["gh", "api", f"{directory}?ref={branch}"], text=True
        )
        current = next((row["sha"] for row in json.loads(listing)
                        if row["name"] == filename), "")
        if current != expected:
            raise RuntimeError("Radar state changed; refusing to overwrite it")
        time.sleep(2 ** attempt)


if __name__ == "__main__":
    sys.stdout.write(publish(sys.argv[1], sys.stdin.read()))
