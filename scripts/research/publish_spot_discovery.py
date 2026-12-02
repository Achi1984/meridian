"""Collect and atomically publish discovery state and its bounded public view."""
import json
import os
import subprocess
from datetime import datetime, timezone

from paper_dashboard_git import BRANCH, api, blob, commit_files
from spot_discovery import Client, build, collect, parse
from spot_observations import intervals

STATE = "spot-discovery-state.json"
REPORT = "spot-discovery.json"
BARS = "spot-discovery-bars.json"
MAX_REPORT_BYTES = 900_000
MAX_COMMIT_INPUT_BYTES = 8_000_000


class SourceUnavailable(RuntimeError):
    """The provider failed completely; do not replace the previous report."""


def snapshot(repo):
    head = api(f"repos/{repo}/git/ref/heads/{BRANCH}")["object"]["sha"]
    tree_id = api(f"repos/{repo}/git/commits/{head}")["tree"]["sha"]
    tree = api(f"repos/{repo}/git/trees/{tree_id}")
    if tree.get("truncated") is not False:
        raise ValueError("incomplete dashboard tree")
    entries = {item["path"]: item for item in tree["tree"] if item["path"] in (STATE, REPORT, BARS)}
    for item in entries.values():
        if item["type"] != "blob" or item["mode"] != "100644":
            raise ValueError("invalid discovery file")
    if (STATE in entries) != (REPORT in entries):
        raise ValueError("discovery state/report mismatch")
    if STATE not in entries:
        if BARS in entries:
            raise ValueError("discovery bar coverage without state")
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
    source = (entries[STATE]["sha"], entries[REPORT]["sha"],
              entries[BARS]["sha"] if BARS in entries else None)
    return head, source, state


def encoded(value):
    return (json.dumps(value, separators=(",", ":"), ensure_ascii=True, allow_nan=False) + "\n").encode()


def public_observations(report):
    """Keep the main contents-API document bounded; publish gap detail separately."""
    bars = {}
    for asset in report["assets"]:
        for key in ("rankMovement", "rankMovementReferenceAt"):
            if asset.get(key) is None:
                asset.pop(key, None)
        interval = asset.get("intervals", {})
        interval.pop("quote", None)  # Quotes are retained on events, not duplicated on every asset.
        market = interval.get("market")
        if isinstance(market, dict) and market.get("identitySource") == "coingecko-binance-ticker":
            interval["market"] = {key: value for key, value in market.items() if key != "identitySource"}
        coverage = interval.pop("barCoverage", None)
        if coverage is not None:
            bars[asset["id"]] = {**coverage,
                "missing": [[gap["startAt"], gap["endAt"]] for gap in coverage["missing"]],
                "agedOutMissing": [[gap["startAt"], gap["endAt"]] for gap in coverage["agedOutMissing"]]}
        for key in ("fiveMinute", "fifteenMinute", "observedAt"):
            if interval.get(key) is None:
                interval.pop(key, None)
    if bars:
        report["coverage"]["observationCollection"]["barCoverageFile"] = BARS
        return {"schemaVersion": 1, "observedAt": report["observedAt"], "assets": bars}
    return None


def run(repo):
    head, source, state = snapshot(repo)
    client = Client()
    rows, coverage = collect(client)
    if not rows:
        if state is None:
            raise SourceUnavailable("ranked_source_unavailable: no prior publication")
        raise SourceUnavailable("ranked_source_unavailable: previous publication retained")
    observation_state = state if state is not None else {}
    observations = intervals(client, rows, observation_state)
    now = datetime.now(timezone.utc)
    if state and parse(state["updatedAt"]) >= now:
        raise ValueError("state timestamp is not older than this scan")
    report, state = build(rows, coverage, observations, state, now)
    if "observations" in observation_state:
        state["observations"] = observation_state["observations"]
    coverage["capabilities"]["continuousIntervals"] = "partial"
    coverage["capabilities"]["markets101To1000"] = "partial"
    coverage["observationCollection"] = {
        "mapped": sum(bool(value.get("market")) for value in observations.values()),
        "withBarCoverage": sum("barCoverage" in value for value in observations.values()),
        "marketRefreshBudget": 4,
        "marketMaxAgeHours": 72,
        "marketIdentitySource": "coingecko-binance-ticker",
        "barWindowHours": 24,
    }
    bars = public_observations(report)
    state["updatedAt"] = now.isoformat().replace("+00:00", "Z")
    public = encoded(report)
    if len(public) > MAX_REPORT_BYTES:
        raise ValueError("public snapshot exceeds safe contents API limit")
    data = {REPORT: public, STATE: encoded(state)}
    if bars:
        bar_data = encoded(bars)
        if len(bar_data) > MAX_REPORT_BYTES:
            raise ValueError("bar coverage snapshot exceeds safe contents API limit")
        data[BARS] = bar_data
    if sum(4 * ((len(value) + 2) // 3) for value in data.values()) > MAX_COMMIT_INPUT_BYTES:
        raise ValueError("discovery commit payload exceeds configured safety limit")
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
