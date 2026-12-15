"""Reconcile closed BTC paper positions against public OKX settlement evidence.

python scripts/research/daytrader_funding.py short-radar.json --save-evidence funding.json
Replay with --evidence funding.json. Optional --marks accepts an array of raw
OKX public/mark-price records (instId, ts, markPx) observed at exact settlement.
"""
import argparse
import json
import math
from pathlib import Path

from daytrader_tp1_shadow import position_id
from okx_rejection_paper import read

SYMBOL = "BTC-USDT-SWAP"
HOUR = 3_600_000


def number(value):
    value = float(value)
    if not math.isfinite(value):
        raise ValueError("nonfinite number")
    return value


def fetch_evidence(windows):
    earliest = min((entry for entry, _ in windows), default=None)
    pages, candles = [], {}
    # Start at the most recent published settlement. Each next page directly
    # follows the preceding page, even if its oldest settlement predates a trade.
    cursor = None
    while earliest is not None:
        params = dict(instId=SYMBOL, limit=100)
        if cursor is not None:
            params["after"] = cursor
        try:
            rows = read("public/funding-rate-history", **params)
        except (OSError, RuntimeError, ValueError):
            break  # Only the contiguous rows already retrieved can bracket a trade.
        if not rows:
            break
        times = [int(row["fundingTime"]) for row in rows]
        if times != sorted(set(times), reverse=True) or (cursor and times[0] >= cursor):
            raise ValueError("funding history did not advance")
        if any(row["instId"] != SYMBOL for row in rows):
            raise ValueError("wrong settlement instrument")
        pages.extend(rows)
        cursor = times[-1]
        if cursor <= earliest or len(rows) < 100:
            break
    for row in pages:
        stamp = int(row["fundingTime"])
        if any(entry <= stamp <= exit_at for entry, exit_at in windows):
            try:
                candles[str(stamp)] = read("market/history-mark-price-candles",
                                           instId=SYMBOL, bar="1m", after=stamp + 1, limit=1)
            except (OSError, RuntimeError, ValueError):
                pass  # Missing marks affect exposed positions only.
    return dict(instrument=SYMBOL, history=pages, markCandles=candles)


def pnl(leg, evidence, marks):
    result = dict(status="unknown", netBeforeFundingUSDT=leg.get("net"), fundingUSDT=None,
                  netAfterFundingUSDT=None, settlements=[])
    try:
        if leg.get("error"):
            raise ValueError(leg["error"])
        entry, fills = leg["at"], leg["fills"]
        quantity = number(leg["quantity"])
        net = number(leg["net"])
        times = [int(f["at"]) for f in fills]
        fractions = [number(f["fraction"]) for f in fills]
        if (quantity <= 0 or leg["side"] not in ("long", "short") or not times
                or min(times) < entry or times != sorted(times) or min(fractions) <= 0
                or abs(sum(fractions) - 1) > 1e-8):
            raise ValueError("invalid closed fill history")
        sign = -1 if leg["side"] == "long" else 1
        if evidence.get("instrument") != SYMBOL:
            raise ValueError("wrong evidence instrument")
        rows = evidence["history"]
        if any(r["instId"] != SYMBOL for r in rows):
            raise ValueError("wrong instrument in history")
        stamps = [int(r["fundingTime"]) for r in rows]
        if (not stamps or sorted(set(stamps), reverse=True) != stamps
                or stamps[-1] > entry or stamps[0] < times[-1]):
            raise ValueError("history does not bracket exposure")
        # A gap beyond the normal maximum funding interval may hide a receipt.
        if any(a-b > 8*HOUR and b < times[-1] and a > entry for a,b in zip(stamps, stamps[1:])):
            raise ValueError("settlement history gap")
        lower = upper = 0.
        approximate = False
        for row, stamp in zip(rows, stamps):
            if not entry <= stamp <= times[-1]:
                continue
            if stamp == entry or stamp in times:
                raise ValueError("settlement and execution order unresolved")
            exposure = quantity * (1-sum(f for t,f in zip(times, fractions) if t < stamp))
            rate = number(row["realizedRate"])
            item = dict(at=stamp, exposedBTC=exposure, realizedRate=rate)
            result["settlements"].append(item)
            if rate == 0:
                item["fundingUSDT"] = 0.
                continue
            exact = {number(m["markPx"]) for m in marks if m["instId"] == SYMBOL
                     and int(m["ts"]) == stamp}
            if len(exact) > 1:
                raise ValueError("conflicting timestamped marks")
            if exact:
                low = high = exact.pop()
                item["markSource"] = "timestamped_mark"
            else:
                candle, = evidence["markCandles"].get(str(stamp), [])
                t, o, h, l, c, confirmed = candle
                low, high = number(l), number(h)
                if (int(t) != stamp or confirmed != "1" or not
                        low <= min(number(o),number(c)) <= max(number(o),number(c)) <= high):
                    raise ValueError("unusable mark candle")
                item["markSource"] = "confirmed_minute_range"
                approximate |= low != high
            if low <= 0:
                raise ValueError("invalid mark price")
            bounds = sorted(sign*rate*exposure*p for p in (low, high))
            item.update(markRange=[low,high], fundingRangeUSDT=bounds)
            lower += bounds[0]
            upper += bounds[1]
        if approximate:
            result.update(reason="exact settlement mark unavailable", fundingRangeUSDT=[lower,upper],
                          netRangeAfterFundingUSDT=[net+lower,net+upper])
        else:
            result.update(status="verified_zero" if lower == 0 else "verified_nonzero",
                          fundingUSDT=lower, netAfterFundingUSDT=net+lower)
    except (ValueError, KeyError, TypeError, OverflowError) as exc:
        result["reason"] = str(exc)
    return result


def build_legs(bot):
    trades, pairs = [], []
    for trade in bot.get("trades", []):
        try:
            trades.append(dict(id=position_id(trade), at=trade["observedAt"], side=trade["side"],
                               quantity=trade["quantity"], fills=trade["fills"],
                               net=sum(number(f["pnlBeforeFundingUSDT"]) for f in trade["fills"])))
        except (ValueError, KeyError, TypeError) as exc:
            trades.append(dict(error=str(exc)))
    for cohort in bot.get("tp1ShadowStudy", {}).get("cohorts", []):
        pair = dict(id=cohort.get("id"), coverageGapped=bool(cohort.get("coverage", {}).get("missed")))
        pairs.append(pair)
        try:
            comparison = cohort["comparison"]
            if comparison["status"] != "matched" or cohort.get("integrityError"):
                raise ValueError("cohort unmatched or incomplete")
            prefix, _, entered = cohort["id"].split(":")
            if prefix != SYMBOL:
                raise ValueError("unexpected cohort instrument")
            baseline = cohort["baselineFills"]
            baseline_net = sum(number(f["pnlBeforeFundingUSDT"]) for f in baseline)
            for name in ("primary", "shadow"):
                pair[name] = dict(at=int(entered), side=cohort["side"], quantity=cohort["quantity"],
                                  fills=baseline + cohort[name+"Fills"],
                                  net=baseline_net + number(comparison[name+"NetBeforeFundingUSDT"]))
        except (KeyError, ValueError, TypeError) as exc:
            pair["error"] = str(exc)
    return trades, pairs


def reconcile(bot, evidence, marks=()):
    trades, pairs = build_legs(bot)
    primary = [dict(id=t.get("id"), **pnl(t,evidence,marks)) for t in trades]
    compared = []
    for pair in pairs:
        row = dict(id=pair["id"], coverageGapped=pair["coverageGapped"], deltaAfterFundingUSDT=None)
        if "error" in pair:
            row.update(status="unknown", reason=pair["error"])
        else:
            for name in ("primary","shadow"):
                row[name] = pnl(pair[name], evidence, marks)
            row["status"] = "unknown"
            if all(row[n]["netAfterFundingUSDT"] is not None for n in ("primary","shadow")):
                row.update(status="verified", deltaAfterFundingUSDT=(
                    row["shadow"]["netAfterFundingUSDT"]-row["primary"]["netAfterFundingUSDT"]))
        compared.append(row)
    total_range = None
    if primary and bot.get("closedCount") == len(primary):
        ranges = [t.get("netRangeAfterFundingUSDT") or [t["netAfterFundingUSDT"]]*2 for t in primary]
        if all(r[0] is not None for r in ranges):
            total_range = [sum(column) for column in zip(*ranges)]
    return dict(instrument=SYMBOL, primary=primary, pairedPositions=compared,
                primaryNetAfterFundingRangeUSDT=total_range,
                reportedClosedCount=bot.get("closedCount"), retainedPrimary=len(trades),
                verifiedPrimary=sum(t["status"] != "unknown" for t in primary),
                registeredPairs=len(pairs), fundingVerifiedPairs=sum(p["status"] == "verified" for p in compared),
                fullyObservedVerifiedPairs=sum(p["status"] == "verified" and not p["coverageGapped"]
                                              for p in compared))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("radar", type=Path)
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--save-evidence", type=Path)
    parser.add_argument("--marks", type=Path)
    args = parser.parse_args()
    bot = json.loads(args.radar.read_text())["marketTrend"]["daytrader"]
    if args.evidence:
        evidence = json.loads(args.evidence.read_text())
    else:
        trades, pairs = build_legs(bot)
        legs = trades + [p[n] for p in pairs if "error" not in p for n in ("primary","shadow")]
        windows = [(leg["at"], leg["fills"][-1]["at"]) for leg in legs
                   if isinstance(leg.get("at"), int) and leg.get("fills")
                   and isinstance(leg["fills"][-1].get("at"), int)]
        evidence = fetch_evidence(windows)
    if args.save_evidence:
        args.save_evidence.write_text(json.dumps(evidence, allow_nan=False))
    marks = json.loads(args.marks.read_text()) if args.marks else []
    print(json.dumps(reconcile(bot, evidence, marks), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
