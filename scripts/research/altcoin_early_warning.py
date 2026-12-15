"""Offline replay of the frozen six-coin #1926 early-warning pilot."""
import argparse
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
import json
import math
import os
import re
from statistics import median
import subprocess

COINS = dict(ethereum="ETH", solana="SOL", ripple="XRP", dogecoin="DOGE",
             cardano="ADA", chainlink="LINK")
STEP = 300_000
HOUR = 12 * STEP


def millis(value):
    instant = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if instant.utcoffset() is None:
        raise ValueError("timezone required")
    return int(instant.timestamp() * 1000)


@dataclass(frozen=True)
class Bar:
    end: int
    open: float
    close: float
    volume: float
    market: tuple


def extract(asset, observed_ms, published_ms, coin_id):
    """Use only the closed bar and verified identity in this publication."""
    try:
        symbol = COINS[coin_id]
        interval = asset["intervals"]
        market = interval["market"]
        candle = interval["fiveMinute"]
        start, end = (millis(candle[k]) for k in ("startAt", "endAt"))
        venue, pair = market["exchange"], market["symbol"]
        rank = asset["rank"]
        valid = (
            asset.get("id", coin_id) == coin_id and asset["symbol"].upper() == symbol
            and type(rank) is int and 1 <= rank <= 1000
            and interval["status"] == "available" and market["base"] == symbol
            and market["quote"] == candle["quoteCurrency"] == "USDT"
            and market["identitySource"] and candle["source"] and venue and pair
            and (venue, pair) == (candle["exchange"], candle["symbol"])
            and end % STEP == 0 and end - start == STEP and end <= observed_ms
            and 0 <= published_ms - end <= 2 * STEP
            and observed_ms < published_ms + 1000
            and millis(interval["observedAt"]) < published_ms + 1000
            and millis(market["observedAt"]) < published_ms + 1000)
        values = [candle[k] for k in ("openQuote", "closeQuote", "volumeQuote")]
        if valid and all(type(x) in (float, int) and math.isfinite(x) and x > 0 for x in values):
            return Bar(end, *values, (venue, pair))
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
        pass
    return None


def classify(bars):
    """True for a qualifying warning, False for a known negative, None for unusable data."""
    if len(bars) != 13 or any(b is None for b in bars):
        return None
    current = bars[-1]
    if any(b.market != current.market or b.end != current.end - STEP * (12 - index)
           for index, b in enumerate(bars)):
        return None
    if any(not all(math.isfinite(x) and x > 0 for x in (b.open, b.close, b.volume))
           for b in bars):
        return None
    closes = [b.close for b in bars[:-1]]
    return (max(closes) / min(closes) <= 1.03
            and current.volume >= 2 * median(b.volume for b in bars[:-1])
            and current.close > max(closes) and current.close > current.open
            and current.close / closes[0] <= 1.05)


def outcome(bars, current, publication, cutoff):
    horizon = publication + HOUR
    if cutoff < horizon:
        return {"status": "immature"}
    first = (publication // STEP + 1) * STEP
    future = [bars.get(end) for end in range(first, horizon + 1, STEP)]
    if any(bar is None or bar.market != current.market for bar in future):
        return {"status": "gap"}
    hits = [b.end for b in future if b.close / current.close >= 1.10]
    return {"status": "hit" if hits else "miss",
            "leadMs": hits[0] - publication if hits else None,
            "maxGainPct": (max(b.close for b in future) / current.close - 1) * 100}


def study(publications):
    """Replay (commit SHA, committer time in ms, spot-discovery report) oldest first."""
    history = {key: {} for key in COINS}
    last_warning = {}
    opportunities = []
    skipped = Counter()
    commits = []
    cutoff = 0
    for sha, publication, report in publications:
        if publication < cutoff:
            raise ValueError("non-monotonic publication time")
        cutoff = publication
        commits.append(sha)
        observed = millis(report["observedAt"])
        rows = {}
        for asset in report["assets"]:
            key = asset.get("id")
            if key in COINS:
                rows[key] = asset if key not in rows else None
        for key in COINS:
            bar = extract(rows.get(key), observed, publication, key)
            if bar is None:
                skipped["missingOrInvalid"] += 1
                continue
            bars = history[key]
            if bar.end in bars:
                skipped["duplicateBar"] += 1
                continue
            bars[bar.end] = bar
            raw = classify([bars.get(bar.end - i * STEP) for i in range(12, -1, -1)])
            if raw is None:
                skipped["insufficientHistory"] += 1
                continue
            warn = raw and publication - last_warning.get(key, -HOUR) >= HOUR
            if warn:
                last_warning[key] = publication
            opportunities.append((key, bar, sha, publication, raw, warn))

    counts = Counter()
    warnings = []
    per_coin = Counter()
    known = Counter(truePositive=0, falsePositive=0, trueNegative=0, falseNegative=0)
    for key, bar, sha, published, raw, warn in opportunities:
        label = outcome(history[key], bar, published, cutoff)
        counts[label["status"]] += 1
        per_coin[key] += 1
        if label["status"] == "hit":
            known["truePositive" if warn else "falseNegative"] += 1
        elif label["status"] == "miss":
            known["falsePositive" if warn else "trueNegative"] += 1
        if warn:
            warnings.append(dict(coin=key, commit=sha, availableMs=published,
                                 candleEndMs=bar.end, close=bar.close, **label))
    return dict(protocol="six-coin-prepump-v1", publications=len(commits),
                firstCommit=commits[0] if commits else None,
                lastCommit=commits[-1] if commits else None,
                eligible=len(opportunities), eligiblePerCoin=dict(per_coin), exclusions=dict(skipped),
                rawMatches=sum(row[4] for row in opportunities), baseline=dict(counts),
                matureWindowCounts=dict(known), warnings=warnings)


def archive(repo, revision, limit):
    if not re.fullmatch(r"[a-fA-F0-9]{40}", revision) or limit < 1:
        raise ValueError("a full immutable commit SHA and positive limit are required")
    def git(*args):
        return subprocess.check_output(["git", "-C", repo, *args], env={
            **os.environ, "GIT_ALLOW_PROTOCOL": "", "GIT_NO_LAZY_FETCH": "1"})
    records = git("log", "--first-parent", "-n", str(limit), "--format=%H %ct",
                  revision, "--", "spot-discovery.json").decode().splitlines()
    if not records:
        raise ValueError("no archived publications found")
    for record in reversed(records):
        sha, stamp = record.split()
        report = json.loads(git("show", sha + ":spot-discovery.json"))
        yield sha, int(stamp) * 1000, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, help="Local archive clone with full data blobs")
    parser.add_argument("--revision", required=True, help="Full paper-dashboard-data commit SHA")
    parser.add_argument("--limit", type=int, default=288, help="Publications including warm-up")
    args = parser.parse_args()
    print(json.dumps(study(archive(args.repo, args.revision, args.limit)), indent=2))


if __name__ == "__main__":
    main()
