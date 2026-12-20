"""Collect and atomically publish discovery state and its bounded public view."""
import json
import gzip
import hashlib
import io
import copy
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

from paper_dashboard_git import BRANCH, api, blob, commit_files
from spot_discovery import Client, build, collect, parse
from spot_observations import intervals
from spot_alternate import secondary_report

STATE = "spot-discovery-state.json"
STATE_GZ = "spot-discovery-state.json.gz"
ARCHIVE_PREFIX = "spot-discovery-events-"
ARCHIVE_EVENTS = 2048
MAX_STATE_BYTES = 64_000_000
MAX_ARCHIVE_BYTES = 16_000_000
MAX_HISTORY_BYTES = 256_000_000
REPORT = "spot-discovery.json"
BARS = "spot-discovery-bars.json"
WARNING = "spot-discovery-early-warning.json"
WARNING_STATE = "altcoinEarlyWarning"
SAMPLED_ASSESSMENT = "spot-discovery-first-sample.json"
SAMPLED_ASSESSMENT_STATE = "altcoinSampledFirstSample"
MAX_REPORT_BYTES = 900_000
MAX_COMMIT_INPUT_BYTES = 8_000_000
MAX_SAMPLED_ASSESSMENT_BYTES = 64_000


def okx_page_experiment_enabled():
    return os.environ.get("SPOT_DISCOVERY_OKX_PAGE_EXPERIMENT") == "1"


class SourceUnavailable(RuntimeError):
    """The provider failed completely; do not replace the previous report."""


def path_receipt(target, history):
    try:
        node = target[history]["nodes"][0]
        oid, stamp = node["oid"], parse(node["committedDate"])
        if isinstance(oid, str) and re.fullmatch(r"[a-f0-9]{40}", oid) and stamp is not None:
            return oid, int(stamp.timestamp() * 1000)
    except (AttributeError, IndexError, KeyError, TypeError, ValueError, OverflowError):
        pass
    return None


def snapshot(repo, receipt=None, sampled_receipt=None):
    if receipt is not None:
        # Resolve the current head/tree and both sidecar receipts in one request.
        owner, name = repo.split("/", 1)
        query = """query($owner:String!,$name:String!,$ref:String!,$warningPath:String!,$sampledPath:String!,$reportPath:String!){
          repository(owner:$owner,name:$name){ref(qualifiedName:$ref){target{... on Commit{
            oid tree{oid}
            warningHistory:history(first:1,path:$warningPath){nodes{oid committedDate}}
            reportHistory:history(first:1,path:$reportPath){nodes{oid committedDate}}
            sampledHistory:history(first:1,path:$sampledPath){nodes{oid committedDate}}
          }}}}}"""
        try:
            target = api("graphql", payload={"query": query, "variables": {
                "owner": owner, "name": name, "ref": "refs/heads/" + BRANCH,
                "warningPath": WARNING, "sampledPath": SAMPLED_ASSESSMENT, "reportPath": REPORT
            }})["data"]["repository"]["ref"]["target"]
            head, tree_id = target["oid"], target["tree"]["oid"]
            warning_time = path_receipt(target, "warningHistory")
            if warning_time is not None:
                receipt.append(warning_time)
            sampled_time = path_receipt(target, "sampledHistory")
            if sampled_receipt is not None and sampled_time and sampled_time == path_receipt(target, "reportHistory"):
                sampled_receipt.append(sampled_time)
        except (subprocess.CalledProcessError, KeyError, ValueError, TypeError):
            return snapshot(repo)
    else:
        head = api(f"repos/{repo}/git/ref/heads/{BRANCH}")["object"]["sha"]
        tree_id = api(f"repos/{repo}/git/commits/{head}")["tree"]["sha"]
    tree = api(f"repos/{repo}/git/trees/{tree_id}")
    if tree.get("truncated") is not False:
        raise ValueError("incomplete dashboard tree")
    entries = {item["path"]: item for item in tree["tree"]
               if item["path"] in (STATE, STATE_GZ, REPORT, BARS, WARNING, SAMPLED_ASSESSMENT)
               or item["path"].startswith(ARCHIVE_PREFIX)}
    for item in entries.values():
        if item["type"] != "blob" or item["mode"] != "100644":
            raise ValueError("invalid discovery file")
    if STATE in entries and STATE_GZ in entries:
        raise ValueError("ambiguous discovery state")
    state_path = STATE_GZ if STATE_GZ in entries else STATE
    if (state_path in entries) != (REPORT in entries):
        raise ValueError("discovery state/report mismatch")
    if state_path not in entries:
        if BARS in entries or SAMPLED_ASSESSMENT in entries:
            raise ValueError("discovery bar coverage without state")
        for path in (STATE, STATE_GZ, REPORT):
            if api(f"repos/{repo}/commits?sha={head}&path={path}&per_page=1"):
                raise ValueError("previous discovery publication is missing")
        return head, None, None
    data = blob(repo, entries[state_path]["sha"])
    if state_path == STATE_GZ:
        envelope = json.loads(decompress_bounded(data, MAX_STATE_BYTES))
        if (not isinstance(envelope, dict) or envelope.get("format") != 1
                or not isinstance(envelope.get("archives"), list)
                or not isinstance(envelope.get("state"), dict)):
            raise ValueError("invalid discovery state envelope")
        state = envelope["state"]
        if "signals" in state:
            raise ValueError("invalid archived signals")
        signals = []
        decoded_archives = {}
        total = 0
        for name in envelope["archives"]:
            if (not isinstance(name, str) or not name.startswith(ARCHIVE_PREFIX)
                    or len(name) != len(ARCHIVE_PREFIX) + 64 + len(".json.gz")
                    or not name.endswith(".json.gz")):
                raise ValueError("invalid discovery archive reference")
            if name not in entries:
                raise ValueError("missing discovery archive")
            if name not in decoded_archives:
                content = blob(repo, entries[name]["sha"])
                if name != archive_name(content):
                    raise ValueError("corrupt discovery archive")
                raw = decompress_bounded(content, MAX_ARCHIVE_BYTES)
                chunk = json.loads(raw)
                if not isinstance(chunk, list) or not chunk or len(chunk) > ARCHIVE_EVENTS:
                    raise ValueError("invalid discovery archive")
                decoded_archives[name] = (chunk, len(raw))
            chunk, size = decoded_archives[name]
            total += size
            if total > MAX_HISTORY_BYTES:
                raise ValueError("discovery history exceeds decoded safety limit")
            signals.extend(copy.deepcopy(chunk))
        state["signals"] = signals
    else:
        if len(data) > MAX_STATE_BYTES:
            raise ValueError("discovery state exceeds decoded safety limit")
        state = json.loads(data)
    if (not isinstance(state, dict) or state.get("schemaVersion") != 1 or not isinstance(state.get("assets"), dict)
            or not isinstance(state.get("signals"), list) or "baselineAt" not in state
            or parse(state.get("updatedAt")) is None):
        raise ValueError("invalid discovery state")
    if sampled_receipt:
        sampled_state = state.get(SAMPLED_ASSESSMENT_STATE)
        entry = entries.get(SAMPLED_ASSESSMENT)
        if (not entry or not isinstance(sampled_state, dict)
                or sampled_state.get("artifactBlob") != entry["sha"]
                or sampled_state.get("observedMs") != int(parse(state["updatedAt"]).timestamp() * 1000)):
            sampled_receipt.clear()
    source = (state_path, entries[state_path]["sha"], entries[REPORT]["sha"],
              entries[BARS]["sha"] if BARS in entries else None,
              entries[WARNING]["sha"] if WARNING in entries else None,
              entries[SAMPLED_ASSESSMENT]["sha"] if SAMPLED_ASSESSMENT in entries else None)
    return head, source, state


def encoded(value):
    return (json.dumps(value, separators=(",", ":"), ensure_ascii=True, allow_nan=False) + "\n").encode()


def blob_sha(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def compressed(value):
    return gzip.compress(encoded(value), compresslevel=6, mtime=0)


def decompress_bounded(data, limit):
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
        decoded = stream.read(limit + 1)
    if len(decoded) > limit:
        raise ValueError("discovery gzip exceeds decoded safety limit")
    return decoded


def archive_name(data):
    return ARCHIVE_PREFIX + hashlib.sha256(data).hexdigest() + ".json.gz"


def payload_size(contents):
    return sum(4 * ((len(value) + 2) // 3) for value in contents.values())


def prepare_archives(signals):
    """Content-address event chunks so unchanged history is never republished."""
    archives = {}
    names = []
    total = 0
    for offset in range(0, len(signals), ARCHIVE_EVENTS):
        chunk = encoded(signals[offset:offset + ARCHIVE_EVENTS])
        if len(chunk) > MAX_ARCHIVE_BYTES:
            raise ValueError("discovery archive exceeds decoded safety limit")
        total += len(chunk)
        data = gzip.compress(chunk, compresslevel=6, mtime=0)
        name = archive_name(data)
        archives[name] = data
        names.append(name)
    if total > MAX_HISTORY_BYTES:
        raise ValueError("discovery state exceeds decoded safety limit")
    return names, archives


def prepare_state(state, *, archive_names=None):
    names, archives = prepare_archives(state["signals"])
    if archive_names is not None:
        archive_names.extend(names)
    return encode_envelope(state, names), archives


def encode_envelope(state, names):
    current = {key: value for key, value in state.items() if key != "signals"}
    envelope = encoded({"format": 1, "state": current, "archives": names})
    if len(envelope) > MAX_STATE_BYTES:
        raise ValueError("discovery state exceeds decoded safety limit")
    return gzip.compress(envelope, compresslevel=6, mtime=0)


def tree_entries(repo, head):
    tree_id = api(f"repos/{repo}/git/commits/{head}")["tree"]["sha"]
    tree = api(f"repos/{repo}/git/trees/{tree_id}")
    if tree.get("truncated") is not False:
        raise ValueError("incomplete dashboard tree")
    return {item["path"]: item for item in tree["tree"]}


def existing_archives(repo, head, archives, entries=None):
    entries = tree_entries(repo, head) if entries is None else entries
    entries = {name: item for name, item in entries.items() if name in archives}
    for name, item in entries.items():
        data = archives[name]
        git_sha = blob_sha(data)
        if (item["type"] != "blob" or item["mode"] != "100644" or item["sha"] != git_sha):
            raise ValueError("discovery archive collision")
    return set(entries)


def publish_with_retry(repo, head, source, contents, headline, deletions=(), required_archives=None, fallback=None):
    for attempt in range(5):
        delete = list(deletions)
        if required_archives is not None:
            entries = tree_entries(repo, head)
            if existing_archives(repo, head, required_archives, entries) != set(required_archives):
                raise ValueError("missing staged discovery archive")
            for name, item in entries.items():
                if name.startswith(ARCHIVE_PREFIX) and name not in required_archives:
                    if item["type"] != "blob" or item["mode"] != "100644":
                        raise ValueError("invalid discovery archive file")
                    delete.append(name)
        elif headline == "Stage discovery event archives":
            existing_archives(repo, head, contents)
        delete_size = len(encoded([{"path": name} for name in delete]))
        if fallback is not None and payload_size(contents) + delete_size > MAX_COMMIT_INPUT_BYTES:
            contents = fallback(MAX_COMMIT_INPUT_BYTES - delete_size)
        if payload_size(contents) + delete_size > MAX_COMMIT_INPUT_BYTES:
            raise ValueError("discovery commit payload exceeds configured safety limit")
        try:
            if delete:
                return commit_files(repo, head, contents, headline, deletions=delete)
            return commit_files(repo, head, contents, headline)
        except subprocess.CalledProcessError:
            latest, current, _ = snapshot(repo)
            if current != source:
                raise ValueError("discovery state changed during collection")
            if latest == head or attempt == 4:
                raise
            head = latest


def public_observations(report):
    """Keep the main contents-API document bounded; publish gap detail separately."""
    bars = {}
    for asset in report["assets"]:
        for key in ("rankMovement", "rankMovementReferenceAt"):
            if asset.get(key) is None:
                asset.pop(key, None)
        interval = asset.get("intervals", {})
        interval.pop("quote", None)  # Quotes are retained on events, not duplicated on every asset.
        coverage = interval.pop("barCoverage", None)
        if coverage is not None:
            bars[asset["id"]] = {**coverage,
                "missing": [[gap["startAt"], gap["endAt"]] for gap in coverage["missing"]],
                "agedOutMissing": [[gap["startAt"], gap["endAt"]] for gap in coverage["agedOutMissing"]]}
        for key in ("fiveMinute", "fifteenMinute", "observedAt"):
            if interval.get(key) is None:
                interval.pop(key, None)
    if bars:
        summary = report["coverage"]["observationCollection"]
        summary["barCoverageFile"] = BARS
        if len(encoded(report)) > MAX_REPORT_BYTES:
            # Absent optional evidence and explicit null both mean unknown.
            for asset in report["assets"]:
                if asset.get("listingAt") is None:
                    asset.pop("listingAt", None)
                    if asset.get("listingStatus") == "unknown":
                        summary["defaultListingStatus"] = "unknown"
                        del asset["listingStatus"]
                metrics = asset.get("metrics", {})
                for field in ("liquidityUsd", "relativeStrengthPct"):
                    if metrics.get(field) is None:
                        metrics.pop(field, None)
            # Keep all aggregate candles, rank data and events in the main report.
            # Retain exact constituent bars by asset ID and interval in the same commit.
            if len(encoded(report)) > MAX_REPORT_BYTES:
                summary["constituentBarsFile"] = BARS
                for asset in report["assets"]:
                    interval = asset.get("intervals", {})
                    for period in ("fiveMinute", "fifteenMinute"):
                        candle = interval.get(period)
                        if isinstance(candle, dict) and "bars" in candle:
                            detail = bars.setdefault(asset["id"], {}).setdefault("constituentBars", {})
                            detail[period] = candle.pop("bars")
        return {"schemaVersion": 1, "observedAt": report["observedAt"], "assets": bars}
    return None


def observation_summary(rows, observations, observation_state, now=None):
    now = now or datetime.now(timezone.utc)
    top = [row for row in rows if row.get("market_cap_rank", 1001) <= 100]
    top_observations = [observations.get(row["id"], {}) for row in top]
    def fresh(value, key, limit):
        timestamp = parse(value.get(key)) if isinstance(value, dict) else None
        return timestamp is not None and 0 <= (now - timestamp).total_seconds() <= limit
    def valid_five(value):
        return (fresh(value.get("market"), "observedAt", 72 * 3600)
                and fresh(value.get("fiveMinute"), "endAt", 600))
    diagnostics = observation_state.get("observations", {}).get("diagnostics", {})
    diagnostics = diagnostics if isinstance(diagnostics, dict) else {}
    top_diagnostics = diagnostics.get("top100", {})
    top_diagnostics = top_diagnostics if isinstance(top_diagnostics, dict) else {}
    pilot = diagnostics.get("pilot101To1000", {})
    pilot = pilot if isinstance(pilot, dict) else {}
    return {
        "mapped": sum(bool(value.get("market")) for value in observations.values()),
        "withBarCoverage": sum("barCoverage" in value for value in observations.values()),
        "top100": {
            "eligible": len(top),
            "mapped": sum(fresh(value.get("market"), "observedAt", 72 * 3600) for value in top_observations),
            "attempted": top_diagnostics.get("attempted", 0),
            "observed": top_diagnostics.get("observed", 0),
            "fiveMinute": sum(valid_five(value) for value in top_observations),
            "fifteenMinute": sum(valid_five(value) and bool(value.get("fifteenMinute"))
                                 for value in top_observations),
        },
        "rank101To1000": {
            "mode": "bounded_rotating_sample",
            "ranked": pilot.get("ranked", sum(101 <= row.get("market_cap_rank", 0) <= 1000 for row in rows)),
            "signalled": pilot.get("signalled", 0),
            "verifiedMapped": pilot.get("verifiedMapped", 0),
            "eligible": pilot.get("eligible", 0),
            "attempted": pilot.get("attempted", 0),
            "observed": pilot.get("observed", 0),
            "byBand": pilot.get("byBand", {}),
            "maxPerScan": pilot.get("maxPerScan", 1),
            "reasons": pilot.get("reasons", {}),
        },
        "marketRefreshBudget": 4,
        "marketMaxAgeHours": 72,
        "barWindowHours": 24,
        "diagnostics": diagnostics,
    }


def diagnose():
    """Run a fresh read-only observation, without reading or publishing dashboard state."""
    client = Client()
    rows, coverage = collect(client)
    state = {}
    observations = (intervals(client, rows, state,
                              okx_page_experiment=okx_page_experiment_enabled()) if rows else {})
    examples = []
    for row in sorted(rows, key=lambda value: value["market_cap_rank"]):
        value = observations.get(row["id"], {})
        if row["market_cap_rank"] <= 100 and value.get("fiveMinute") and value.get("fifteenMinute"):
            examples.append({"id": row["id"], "rank": row["market_cap_rank"],
                             "market": value["market"], "fiveMinute": value["fiveMinute"],
                             "fifteenMinute": value["fifteenMinute"]})
        if len(examples) == 3:
            break
    return {"alternate": secondary_report(client, rows, coverage, observations), "ranked": {"status": coverage["status"], "uniqueAssets": coverage["uniqueAssets"],
                       "staleAssets": len(coverage["staleAssets"]), "pages": coverage["pages"]},
            "observationCollection": observation_summary(rows, observations, state), "examples": examples}


SLOT_MS = 300_000


def publication_slot(created_at, requested=""):
    created = parse(created_at)
    if created is None or created.tzinfo is None:
        raise ValueError("invalid workflow creation time")
    created_ms = int(created.timestamp() * 1000)
    if not requested:
        return created_ms - created_ms % SLOT_MS
    if not requested.isascii() or not requested.isdecimal() or len(requested) > 16:
        raise ValueError("invalid requested slot")
    slot = int(requested)
    if slot % SLOT_MS or not 0 <= created_ms - slot < 2 * SLOT_MS:
        raise ValueError("requested slot outside dispatch window")
    return slot


def run(repo, slot=None):
    receipt, sampled_receipt = [], []
    head, source, state = snapshot(repo, receipt, sampled_receipt)
    if slot is not None and state is not None and state.get("publicationSlotMs", -1) >= slot:
        print("Discovery already published for this slot or a later slot", file=sys.stderr)
        return head
    previous_sampled = state.get(SAMPLED_ASSESSMENT_STATE) if state else None
    if previous_sampled is None and source and source[-1]:
        # A previous sampled publication exists but its private state no longer fits.
        previous_sampled = {"reset": True, "observedMs": int(parse(state["updatedAt"]).timestamp() * 1000)}
    client = Client()
    rows, coverage = collect(client)
    if not rows:
        if state is None:
            raise SourceUnavailable("ranked_source_unavailable: no prior publication")
        raise SourceUnavailable("ranked_source_unavailable: previous publication retained")
    observation_state = state if state is not None else {}
    experiment = okx_page_experiment_enabled()
    observations = (intervals(client, rows, observation_state, slot_ms=slot,
                              okx_page_experiment=experiment)
                    if slot is not None else intervals(client, rows, observation_state,
                                                       okx_page_experiment=experiment))
    now = datetime.now(timezone.utc)
    if state and parse(state["updatedAt"]) >= now:
        raise ValueError("state timestamp is not older than this scan")
    report, state = build(rows, coverage, observations, state, now)
    if "observations" in observation_state:
        state["observations"] = observation_state["observations"]
    coverage["capabilities"]["continuousIntervals"] = "partial"
    coverage["capabilities"]["markets101To1000"] = "partial"
    coverage["observationCollection"] = observation_summary(rows, observations, observation_state, now)
    if slot is not None:
        state["publicationSlotMs"] = slot
        report["publicationSlotMs"] = slot
    prior_warning = state.pop(WARNING_STATE, None)
    warning = None
    try:
        from altcoin_forward_warning import forward
        warning_state, warning = forward(report, prior_warning, receipt[0] if receipt else None)
    except Exception as error:
        # The independent shadow experiment must never block the core snapshot.
        print("Early warning unavailable:", type(error).__name__, file=sys.stderr)
        # Drop pending evidence because the next receipt will refer to this failure.
        # A full hour's hold covers an ambiguous preceding warning after restart.
        warning_state = {"observedMs": int(now.timestamp() * 1000), "reset": True}
        warning = {"mode": "observe_only", "observedAt": report["observedAt"], "status": "unavailable"}
    bars = public_observations(report)
    state["updatedAt"] = now.isoformat().replace("+00:00", "Z")
    observed_ms = int(now.timestamp() * 1000)
    reset_sampled = {"protocol": "sampled-first-sample-v1", "observedMs": observed_ms,
                     "unknownCooldownUntilMs": observed_ms + 3_600_000, "reset": True}
    try:
        from altcoin_sampled_forward import forward as sampled_forward
        sampled_state, sampled_assessment = sampled_forward(
            report, previous_sampled,
            sampled_receipt[0] if sampled_receipt else None, source_state=state)
        sampled_bytes = encoded(sampled_assessment)
        if len(sampled_bytes) > MAX_SAMPLED_ASSESSMENT_BYTES:
            raise ValueError("sampled assessment exceeds size limit")
        state[SAMPLED_ASSESSMENT_STATE] = {**sampled_state, "artifactBlob": blob_sha(sampled_bytes)}
    except Exception as error:
        print("Sampled first-sample assessment unavailable:", type(error).__name__, file=sys.stderr)
        state[SAMPLED_ASSESSMENT_STATE] = reset_sampled
        sampled_assessment = {
            "protocol": "sampled-first-sample-v1", "mode": "observe_only",
            "observedAt": report["observedAt"],
            "availabilityClock": "introducing_git_commit_committedDate",
            "previousAssessment": None,
            "assessment": {"status": "unavailable",
                           "evidenceStatus": "Optional assessment unavailable.",
                           "assetIdentity": {"id": None, "symbol": None},
                           "rank": None, "rankObservedAt": None, "rankBand": "unknown",
                           "route": None, "barEndMs": None,
                           "decision": {"status": "observer_error", "rawMatch": None}},
        }
        sampled_bytes = encoded(sampled_assessment)
    public = encoded(report)
    if len(public) > MAX_REPORT_BYTES and "conflictManifest" in report["coverage"]:
        # Prefer an explicit incomplete proof to losing the entire scanner publication.
        report["coverage"]["conflictManifest"] = {
            "format": "meridian-spot-rank-conflicts-v1", "schemaVersion": 1,
            "complete": False, "reason": "snapshot_byte_limit",
        }
        public = encoded(report)
    if len(public) > MAX_REPORT_BYTES:
        raise ValueError("public snapshot exceeds safe contents API limit")
    state[WARNING_STATE] = warning_state
    archive_names, archives = prepare_archives(state["signals"])
    core_data = {REPORT: public}
    if bars:
        bar_data = encoded(bars)
        if len(bar_data) > MAX_REPORT_BYTES:
            raise ValueError("bar coverage snapshot exceeds safe contents API limit")
        core_data[BARS] = bar_data

    # All primary providers, signal clocks and forward assessments are complete.
    # Optional data must yield to the full core publication, including on retry.
    extras = None
    registry = state.pop("contractRegistry", None)
    if coverage.get("staleAssets") or coverage.get("status") == "partial":
        secondary = secondary_report(client, rows, coverage, observations, {"contractRegistry": registry or {}})
        registry = getattr(client, "contract_cache", None)
        enriched = encoded({**report, "coverage": {**report["coverage"], "alternatePrices": secondary}})
        if len(enriched) <= MAX_REPORT_BYTES:
            extras = enriched

    def fit_publication(budget):
        # Prefer the full snapshot, then preserve the existing warning pilot and core.
        # The compact reset is optional when even its bytes would exceed a limit.
        for sampled, keep_warning in (("full", True), ("reset", True), ("omit", True), ("omit", False)):
            candidate = dict(core_data)
            current = state.copy()
            if sampled == "full":
                candidate[SAMPLED_ASSESSMENT] = sampled_bytes
            elif sampled == "reset":
                current[SAMPLED_ASSESSMENT_STATE] = reset_sampled
            else:
                current.pop(SAMPLED_ASSESSMENT_STATE, None)
            if keep_warning and warning:
                candidate[WARNING] = encoded(warning)
            else:
                current.pop(WARNING_STATE, None)
            try:
                candidate[STATE_GZ] = encode_envelope(current, archive_names)
            except ValueError:
                if not keep_warning:
                    raise
                continue
            if payload_size(candidate) <= budget:
                if extras is not None and payload_size({**candidate, REPORT: extras}) <= budget:
                    candidate[REPORT] = extras
                if registry and sampled == "full":
                    try:
                        cached = encode_envelope({**current, "contractRegistry": registry}, archive_names)
                    except ValueError:
                        return candidate
                    if payload_size({**candidate, STATE_GZ: cached}) <= budget:
                        candidate[STATE_GZ] = cached
                return candidate
        raise ValueError("discovery commit payload exceeds configured safety limit")

    data = fit_publication(MAX_COMMIT_INPUT_BYTES)
    present = existing_archives(repo, head, archives) if archives else set()
    batch = {}
    for name, content in archives.items():
        if name in present:
            continue
        if payload_size({name: content}) > MAX_COMMIT_INPUT_BYTES:
            raise ValueError("discovery archive exceeds configured safety limit")
        if batch and payload_size({**batch, name: content}) > MAX_COMMIT_INPUT_BYTES:
            head = publish_with_retry(repo, head, source, batch, "Stage discovery event archives")
            batch = {}
        batch[name] = content
    if batch:
        head = publish_with_retry(repo, head, source, batch, "Stage discovery event archives")
    return publish_with_retry(repo, head, source, data, "Update cross-chain discovery snapshot",
                              deletions=(STATE,) if source and source[0] == STATE else (),
                              required_archives=archives, fallback=fit_publication)


if __name__ == "__main__":
    if sys.argv[1:] == ["--diagnose"]:
        print(json.dumps(diagnose(), separators=(",", ":"), allow_nan=False))
    elif not sys.argv[1:]:
        repo = os.environ["GITHUB_REPOSITORY"]
        run_id = os.environ.get("GITHUB_RUN_ID")
        slot = None
        if run_id:
            created_at = api(f"repos/{repo}/actions/runs/{int(run_id)}")["created_at"]
            slot = publication_slot(created_at, os.environ.get("DISCOVERY_REQUESTED_SLOT", ""))
        print(run(repo, slot))
    else:
        raise SystemExit("usage: publish_spot_discovery.py [--diagnose]")
