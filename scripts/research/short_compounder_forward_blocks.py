"""Offline repeatability report for the BTC Short Compounder.

Reads a saved btc-compound-paper.json (argument or stdin) and never touches the
network, producer, dashboard, capital or parameters. Closed Short trades are
split by UTC calendar week (Monday 00:00) of ENTRY, using the paired fixed-risk
arm recorded on the same fills as reference.
"""
import json
import math
import sys

HOUR = 3600000
DAY = 24 * HOUR
WEEK = 7 * DAY
START_BALANCE = 1000.0
DRAWDOWN_SCOPE = ("realized closed-trade equity per arm, ordered by exit bar, starting at "
                  "1000 USDT; open-position mark-to-market and unverified funding gaps excluded")
FUNDING_NOTE = ("trades with unverifiedFundingHours missing or non-empty carry unverified "
                "funding; their net is included and counted per block")


def week_start(ms):
    days = ms // DAY
    return (days - (days + 3) % 7) * DAY


def _num(v):
    return type(v) in (int, float) and math.isfinite(v)


def _hour(v):
    return type(v) is int and v >= 0 and v % HOUR == 0


def _round(v):
    return None if v is None else round(v, 8)


def _drawdown(trades, arm):
    balance = peak = START_BALANCE
    worst = worst_pct = 0.0
    for trade in sorted(trades, key=lambda t: (t["exitBar"], t["entryBar"])):
        balance += trade["net"][arm]
        peak = max(peak, balance)
        worst = max(worst, peak - balance)
        worst_pct = max(worst_pct, 1 - balance / peak)
    return {"maxUSDT": _round(worst), "maxFraction": _round(worst_pct), "scope": DRAWDOWN_SCOPE}


def _summary(trades):
    compound = [t["net"]["compound"] for t in trades]
    fixed = [t["net"]["fixed"] for t in trades]
    wins = [v for v in compound if v > 0]
    gross = math.fsum(wins)
    best = max(wins, default=None)
    return {
        "trades": len(trades),
        "wins": len(wins),
        "losses": sum(1 for v in compound if v < 0),
        "flat": sum(1 for v in compound if v == 0),
        "compoundNetUSDT": _round(math.fsum(compound)),
        "fixedNetUSDT": _round(math.fsum(fixed)),
        "bestWinnerCompoundUSDT": _round(best),
        "bestWinnerShareOfGrossWins": _round(best / gross) if best is not None else None,
        "bestWinnerShareNote": None if best is not None else "undefined: no winning trade",
        "compoundNetExcludingBestWinnerUSDT": _round(math.fsum(compound) - best) if best is not None else None,
        "fixedNetSameEntryExcludingBestWinnerUSDT": None if best is None else _round(
            math.fsum(fixed) - max(trades, key=lambda t: t["net"]["compound"])["net"]["fixed"]),
        "unverifiedFundingTrades": sum(1 for t in trades if t["unverified"]),
        "drawdownCompound": _drawdown(trades, "compound"),
        "drawdownFixed": _drawdown(trades, "fixed"),
    }


def build_report(report):
    out = {"scope": "Short Compounder closed trades, offline, UTC week of entry",
           "fundingDisclosure": FUNDING_NOTE, "issues": []}
    issues = out["issues"]
    bots = report.get("bots") if isinstance(report, dict) else None
    bot = bots.get("Short") if isinstance(bots, dict) else None
    trades = bot.get("trades") if isinstance(bot, dict) else None
    start, cursor = (report.get("start"), report.get("cursor")) if isinstance(report, dict) else (None, None)
    if not isinstance(trades, list) or not _hour(start) or not _hour(cursor) or cursor < start:
        issues.append("journal missing: no Short trades list or no valid start/cursor")
        out.update(status="INSUFFICIENT", weeks=[], total=None)
        return out

    valid, seen, conflicts, last_exit = [], {}, set(), None
    for raw in trades:
        if not isinstance(raw, dict):
            issues.append("malformed trade ignored")
            continue
        net, entry, exit_ = raw.get("net"), raw.get("entryBar"), raw.get("exitBar")
        if not (isinstance(net, dict) and _num(net.get("compound")) and _num(net.get("fixed"))):
            issues.append(f"unpriced trade ignored: entryBar={entry}")
            continue
        if not (_hour(entry) and _hour(exit_)) or exit_ < entry:
            issues.append(f"invalid chronology ignored: entryBar={entry} exitBar={exit_}")
            continue
        if entry < start or exit_ >= cursor:
            issues.append(f"outside frozen window ignored: entryBar={entry} exitBar={exit_}")
            continue
        if entry in seen:
            if seen[entry] != raw:
                conflicts.add(entry)
                issues.append(f"conflicting trades excluded: entryBar={entry}")
            else:
                issues.append(f"duplicate ignored: entryBar={entry} exitBar={exit_}")
            continue
        seen[entry] = raw
        if last_exit is not None and exit_ < last_exit:
            issues.append(f"journal out of chronological order at exitBar={exit_}; sorted")
        last_exit = exit_ if last_exit is None else max(last_exit, exit_)
        cover = raw.get("unverifiedFundingHours")
        valid.append({"entryBar": entry, "exitBar": exit_,
                      "net": {"compound": float(net["compound"]), "fixed": float(net["fixed"])},
                      "unverified": cover != []})
    valid = [row for row in valid if row["entryBar"] not in conflicts]
    valid.sort(key=lambda t: (t["entryBar"], t["exitBar"]))

    account = bot.get("compound")
    closed = account.get("closed") if isinstance(account, dict) else None
    truncated = type(closed) is int and closed != len(trades)
    if truncated:
        issues.append(f"possible truncation: closed counter {closed} != journal length {len(trades)}")
    if type(closed) is not int or closed < 0:
        issues.append("invalid or absent closed counter; completeness unverified")
    position = bot.get("position")
    last = cursor - 1
    weeks = []
    w = week_start(start)
    while w <= week_start(last):
        block = [t for t in valid if w <= t["entryBar"] < w + WEEK]
        row = {"weekStartUTC": w, "weekEndUTC": w + WEEK,
               "status": "ONGOING" if w + WEEK > cursor else "COMPLETE",
               "coveredFrom": max(w, start), "coveredTo": min(w + WEEK, cursor),
               "partialCoverage": w < start or w + WEEK > cursor,
               "openPositionEntered": bool(isinstance(position, dict) and
                                           type(position.get("at")) is int and
                                           w <= position["at"] < w + WEEK)}
        row.update(_summary(block))
        weeks.append(row)
        w += WEEK
    out.update(status="TRUNCATED" if truncated else "PARTIAL" if issues else "EMPTY" if not valid else "OK",
               start=start, cursor=cursor, duplicatesAndInvalid=len(trades) - len(valid),
               weeks=weeks, total=_summary(valid),
               losingWeeks=sum(1 for r in weeks if r["compoundNetUSDT"] < 0),
               emptyWeeks=sum(1 for r in weeks if r["trades"] == 0))
    return out


def main(argv):
    text = open(argv[1]).read() if len(argv) > 1 else sys.stdin.read()
    print(json.dumps(build_report(json.loads(text)), allow_nan=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main(sys.argv)
