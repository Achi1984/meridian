"""Offline BTC/ETH four-hour relative mean-reversion replay.

All fills are deterministic candle-open/close proxies unless an exact-time
top-of-book quote is supplied. This module has no network or runtime access.
"""

from __future__ import annotations

from datetime import datetime, timezone
from math import isfinite, log
from random import Random
from statistics import median, pstdev

RULESET = "BTC-ETH-RELATIVE-MEAN-REVERSION-V1-FROZEN"
BTC = "BTC-USDT"
ETH = "ETH-USDT"
ASSETS = (BTC, ETH)
BAR_MS = 4 * 60 * 60 * 1000
DAY_MS = 24 * 60 * 60 * 1000
LOOKBACK_BARS = 120
VOLUME_LOOKBACK_BARS = 180
MAX_HOLD_BARS = 6
ENTRY_Z = 2.0
EXIT_Z = 0.5
NOTIONAL_USDT = 100.0
FEE_BPS_PER_FILL = 5.0
PROXY_HALF_SPREAD_BPS_PER_FILL = 1.0
BASE_IMPACT_BPS_PER_FILL = 1.0
STRESS_TOTAL_IMPACT_BPS_PER_FILL = 20.0
CONTROL_SEED = 20261201
CONTROL_DRAWS = 100

EVALUATION_START_MS = int(datetime(2020, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
EVALUATION_END_MS = int(datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp() * 1000)
EXCLUDED_BLOCKS = (
    (
        int(datetime(2026, 10, 20, tzinfo=timezone.utc).timestamp() * 1000),
        int(datetime(2026, 11, 3, tzinfo=timezone.utc).timestamp() * 1000),
    ),
    (
        int(datetime(2026, 11, 3, tzinfo=timezone.utc).timestamp() * 1000),
        int(datetime(2026, 11, 17, tzinfo=timezone.utc).timestamp() * 1000),
    ),
)


def _number(value, name, *, positive=False, nonnegative=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError(f"INVALID_NUMBER:{name}")
    result = float(value)
    if positive and result <= 0:
        raise ValueError(f"NONPOSITIVE:{name}")
    if nonnegative and result < 0:
        raise ValueError(f"NEGATIVE:{name}")
    return result


def _timestamp(value, name):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"INVALID_TIMESTAMP:{name}")
    if value % BAR_MS:
        raise ValueError(f"UNALIGNED_4H_TIMESTAMP:{name}")
    return value


def _parse_candles(rows, asset):
    if not isinstance(rows, list):
        raise ValueError(f"INVALID_CANDLES:{asset}")
    result = {}
    for row in rows:
        if not isinstance(row, dict) or row.get("closed") is not True:
            raise ValueError(f"UNCLOSED_OR_MALFORMED_CANDLE:{asset}")
        at = _timestamp(row.get("openTime"), f"{asset}.openTime")
        candle = {
            "open": _number(row.get("open"), f"{asset}.open", positive=True),
            "close": _number(row.get("close"), f"{asset}.close", positive=True),
            "quoteVolume": _number(
                row.get("quoteVolume"), f"{asset}.quoteVolume", nonnegative=True
            ),
        }
        if at in result:
            raise ValueError(f"DUPLICATE_CANDLE:{asset}:{at}")
        result[at] = candle
    return result


def _parse_funding(payload, asset):
    rows = payload.get("funding", {}).get(asset, [])
    if not isinstance(rows, list):
        raise ValueError(f"INVALID_FUNDING:{asset}")
    result = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError(f"MALFORMED_FUNDING:{asset}")
        at = row.get("time")
        if isinstance(at, bool) or not isinstance(at, int) or at < 0:
            raise ValueError(f"INVALID_FUNDING_TIME:{asset}")
        rate = _number(row.get("rate"), f"{asset}.rate")
        mark = _number(row.get("markPrice"), f"{asset}.markPrice", positive=True)
        if at in seen:
            raise ValueError(f"DUPLICATE_FUNDING:{asset}:{at}")
        seen.add(at)
        result.append((at, rate, mark))
    result.sort()
    coverage = payload.get("fundingCoverage", {}).get(asset)
    complete = (
        isinstance(coverage, dict)
        and coverage.get("complete") is True
        and isinstance(coverage.get("source"), str)
        and bool(coverage["source"].strip())
        and isinstance(coverage.get("start"), int)
        and not isinstance(coverage.get("start"), bool)
        and isinstance(coverage.get("end"), int)
        and not isinstance(coverage.get("end"), bool)
        and coverage["start"] <= coverage["end"]
    )
    return result, coverage if complete else None


def _parse_quotes(payload, asset):
    rows = payload.get("quotes", {}).get(asset, [])
    if not isinstance(rows, list):
        raise ValueError(f"INVALID_QUOTES:{asset}")
    result = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError(f"MALFORMED_QUOTE:{asset}")
        at = row.get("time")
        if isinstance(at, bool) or not isinstance(at, int) or at < 0:
            raise ValueError(f"INVALID_QUOTE_TIME:{asset}")
        if at in result:
            raise ValueError(f"DUPLICATE_QUOTE:{asset}:{at}")
        bid, ask = row.get("bid"), row.get("ask")
        try:
            bid = _number(bid, f"{asset}.bid", positive=True)
            ask = _number(ask, f"{asset}.ask", positive=True)
            result[at] = (bid, ask) if bid <= ask else None
        except ValueError:
            result[at] = None
    return result


def _in_excluded_block(at):
    return any(start <= at < end for start, end in EXCLUDED_BLOCKS)


def _overlaps_excluded(start, end):
    return any(start < block_end and end > block_start
               for block_start, block_end in EXCLUDED_BLOCKS)


def _features(rows, index, contiguous):
    if contiguous < VOLUME_LOOKBACK_BARS or index < VOLUME_LOOKBACK_BARS:
        return None
    prior = rows[index - LOOKBACK_BARS:index]
    ratio_series = [log(row[BTC]["close"] / row[ETH]["close"]) for row in prior]
    dispersion = pstdev(ratio_series)
    if not isfinite(dispersion) or dispersion <= 0:
        return None
    ratio = log(rows[index][BTC]["close"] / rows[index][ETH]["close"])
    z = (ratio - median(ratio_series)) / dispersion
    volume_medians = {
        asset: median(
            row[asset]["quoteVolume"] for row in rows[index - VOLUME_LOOKBACK_BARS:index]
        )
        for asset in ASSETS
    }
    if any(value <= 0 for value in volume_medians.values()):
        return None
    volume_ratios = {
        asset: rows[index][asset]["quoteVolume"] / volume_medians[asset]
        for asset in ASSETS
    }
    if not all(isfinite(value) for value in (z, *volume_ratios.values())):
        return None
    return {
        "z": z,
        "volumeRatios": volume_ratios,
        "liquidityStratum": "HIGH" if min(volume_ratios.values()) >= 2.0 else "LOW",
    }


def _block(at):
    return datetime.fromtimestamp(at / 1000, timezone.utc).strftime("%Y-%m")


def _fill(asset, at, mid, order_side, quotes):
    quote = quotes[asset].get(at, "absent")
    if isinstance(quote, tuple):
        reference = sum(quote) / 2.0
        raw = quote[1] if order_side > 0 else quote[0]
        spread_cost_per_unit = max(0.0, order_side * (raw - reference))
        quote_status = "observed"
    else:
        reference = mid
        raw = mid * (1.0 + order_side * PROXY_HALF_SPREAD_BPS_PER_FILL / 10_000.0)
        spread_cost_per_unit = mid * PROXY_HALF_SPREAD_BPS_PER_FILL / 10_000.0
        quote_status = "proxy_invalid" if quote is None else "proxy_unavailable"
    if quote_status == "observed":
        base = raw + order_side * reference * BASE_IMPACT_BPS_PER_FILL / 10_000.0
        stressed = (
            raw + order_side * reference * STRESS_TOTAL_IMPACT_BPS_PER_FILL / 10_000.0
        )
    else:
        base = raw + order_side * reference * BASE_IMPACT_BPS_PER_FILL / 10_000.0
        stressed = raw + order_side * reference * STRESS_TOTAL_IMPACT_BPS_PER_FILL / 10_000.0
    return {
        "reference": reference,
        "raw": raw,
        "base": base,
        "stress": stressed,
        "spreadCostPerUnit": spread_cost_per_unit,
        "baseImpactCostPerUnit": abs(base - raw),
        "quoteStatus": quote_status,
    }


def _funding_result(entry_at, exit_at, positions, quantities, funding, coverage):
    if any(coverage[asset] is None for asset in ASSETS):
        return None, "OFFICIAL_FUNDING_COVERAGE_MISSING"
    total = 0.0
    for asset in ASSETS:
        proof = coverage[asset]
        if proof["start"] > entry_at or proof["end"] < exit_at:
            return None, f"OFFICIAL_FUNDING_COVERAGE_GAP:{asset}"
        for at, rate, mark in funding[asset]:
            if entry_at < at <= exit_at:
                total -= positions[asset] * quantities[asset] * mark * rate
    return total, None


def _evaluate_trade(trade_id, entry_index, exit_index, direction, rows, funding, coverage, quotes,
                    exit_reason):
    entry_at = rows[entry_index]["time"]
    exit_at = rows[exit_index]["time"]
    positions = {BTC: -direction, ETH: direction}
    fills = {}
    quantities = {}
    for asset in ASSETS:
        side = positions[asset]
        entry = _fill(asset, entry_at, rows[entry_index][asset]["open"], side, quotes)
        quantities[asset] = NOTIONAL_USDT / entry["base"]
        exit_fill = _fill(asset, exit_at, rows[exit_index][asset]["open"], -side, quotes)
        fills[asset] = (entry, exit_fill)

    gross = fees = stress_fees = spread_cost = base_impact = stress_impact = 0.0
    base_fill_cashflow = stress_fill_cashflow = 0.0
    quote_statuses = []
    for asset in ASSETS:
        position = positions[asset]
        quantity = quantities[asset]
        entry, exit_fill = fills[asset]
        gross += quantity * position * (exit_fill["reference"] - entry["reference"])
        base_fee = quantity * (entry["base"] + exit_fill["base"]) * FEE_BPS_PER_FILL / 10_000.0
        stress_fee = quantity * (entry["stress"] + exit_fill["stress"]) * FEE_BPS_PER_FILL / 10_000.0
        fees += base_fee
        stress_fees += stress_fee
        base_fill_cashflow += quantity * position * (exit_fill["base"] - entry["base"]) - base_fee
        stress_fill_cashflow += (
            quantity * position * (exit_fill["stress"] - entry["stress"]) - stress_fee
        )
        spread_cost += quantity * (entry["spreadCostPerUnit"] + exit_fill["spreadCostPerUnit"])
        base_impact += quantity * (
            entry["baseImpactCostPerUnit"] + exit_fill["baseImpactCostPerUnit"]
        )
        stress_impact += quantity * (
            abs(entry["stress"] - entry["raw"]) + abs(exit_fill["stress"] - exit_fill["raw"])
        )
        quote_statuses.extend((entry["quoteStatus"], exit_fill["quoteStatus"]))

    funding_pnl, funding_error = _funding_result(
        entry_at, exit_at, positions, quantities, funding, coverage
    )
    stress_incremental_impact = sum(
        quantities[asset] * (
            abs(fills[asset][0]["stress"] - fills[asset][0]["base"])
            + abs(fills[asset][1]["stress"] - fills[asset][1]["base"])
        )
        for asset in ASSETS
    )
    complete = funding_error is None
    return {
        "id": trade_id,
        "entryAt": entry_at,
        "exitAt": exit_at,
        "direction": "SHORT_BTC_LONG_ETH" if direction > 0 else "LONG_BTC_SHORT_ETH",
        "btcPosition": positions[BTC],
        "ethPosition": positions[ETH],
        "notionalPerLegUSDT": NOTIONAL_USDT,
        "durationBars": exit_index - entry_index,
        "durationHours": (exit_at - entry_at) / (60 * 60 * 1000),
        "exitReason": exit_reason,
        "referenceMoveUSDT": gross,
        "spreadCostUSDT": spread_cost,
        "baseImpactCostUSDT": base_impact,
        "feeCostUSDT": fees,
        "baseFillCashflowUSDT": base_fill_cashflow,
        "stressImpactCostUSDT": stress_impact,
        "stressIncrementalImpactUSDT": stress_incremental_impact,
        "stressFeeCostUSDT": stress_fees,
        "stressFillCashflowUSDT": stress_fill_cashflow,
        "fundingPnlUSDT": funding_pnl,
        "netUSDT": base_fill_cashflow + funding_pnl if complete else None,
        "stressNetUSDT": stress_fill_cashflow + funding_pnl if complete else None,
        "quoteEvidence": "observed" if all(s == "observed" for s in quote_statuses) else "proxy_or_missing",
        "quoteFallbackFills": sum(s != "observed" for s in quote_statuses),
        "costEvidenceComplete": complete,
        "missingEvidence": [] if complete else [funding_error],
    }


def _incomplete_trade(trade_id, entry_at, direction, reason):
    return {
        "id": trade_id,
        "entryAt": entry_at,
        "exitAt": None,
        "direction": "SHORT_BTC_LONG_ETH" if direction > 0 else "LONG_BTC_SHORT_ETH",
        "exitReason": reason,
        "netUSDT": None,
        "stressNetUSDT": None,
        "costEvidenceComplete": False,
        "missingEvidence": [reason],
    }


def _value_distribution(values):
    values = sorted(values)
    if not values:
        return {
            "count": 0, "meanUSDT": None, "medianUSDT": None,
            "positiveFraction": None,
        }
    n = len(values)
    middle = n // 2
    med = values[middle] if n % 2 else (values[middle - 1] + values[middle]) / 2
    return {
        "count": n,
        "meanUSDT": sum(values) / n,
        "medianUSDT": med,
        "positiveFraction": sum(value > 0 for value in values) / n,
    }


def _distribution(trades, field):
    values = [trade[field] for trade in trades if trade.get(field) is not None]
    summary = _value_distribution(values)
    if not values:
        return {**summary, "maxDrawdownUSDT": None}
    cumulative = peak = max_drawdown = 0.0
    for value in (trade[field] for trade in sorted(
        (trade for trade in trades if trade.get(field) is not None),
        key=lambda item: (item.get("exitAt", 0), item.get("id", "")),
    )):
        cumulative += value
        peak = max(peak, cumulative)
        max_drawdown = max(max_drawdown, peak - cumulative)
    return {**summary, "maxDrawdownUSDT": max_drawdown}


def _candidate_id(at):
    return datetime.fromtimestamp(at / 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _control_draws(signals, candidates, rows, funding, coverage, quotes, seed, draw_count):
    signal_times = {trade["entryAt"] for trade in signals}
    usable = [candidate for candidate in candidates if candidate["entryAt"] not in signal_times]
    groups = {}
    for candidate in usable:
        key = (candidate["dateBlock"], candidate["utcHour"], candidate["liquidityStratum"])
        groups.setdefault(key, []).append(candidate)
    by_time = {row["time"]: index for index, row in enumerate(rows)}
    rng = Random(seed)
    output = []
    for draw_index in range(draw_count):
        pools = {key: values[:] for key, values in groups.items()}
        for values in pools.values():
            rng.shuffle(values)
        targets = {}
        for signal in signals:
            key = (
                signal["dateBlock"],
                signal["utcHour"],
                signal["liquidityStratum"],
            )
            targets.setdefault(key, []).append(signal)
        chosen_times = set()
        accepted_intervals = []
        matched = []
        unmatched = []
        for key in sorted(targets):
            group_signals = sorted(targets[key], key=lambda item: item["entryAt"])
            durations = [item["durationBars"] for item in group_signals if item.get("durationBars")]
            rng.shuffle(durations)
            for signal, duration in zip(group_signals, durations):
                matches = []
                for candidate in pools.get(key, []):
                    entry_index = by_time[candidate["entryAt"]]
                    exit_index = entry_index + duration
                    candidate_exit_at = (
                        rows[exit_index]["time"] if exit_index < len(rows) else None
                    )
                    if (
                        candidate["entryAt"] in chosen_times
                        or candidate_exit_at is None
                        or any(
                            candidate["entryAt"] < occupied_exit
                            and candidate_exit_at > occupied_entry
                            for occupied_entry, occupied_exit in accepted_intervals
                        )
                        or exit_index >= len(rows)
                        or candidate_exit_at >= EVALUATION_END_MS
                        or candidate_exit_at - candidate["entryAt"] > DAY_MS
                        or _overlaps_excluded(candidate["entryAt"], candidate_exit_at)
                        or any(
                            rows[i]["time"] - rows[i - 1]["time"] != BAR_MS
                            for i in range(entry_index + 1, exit_index + 1)
                        )
                    ):
                        continue
                    matches.append(candidate)
                if not matches:
                    unmatched.append({
                        "signalId": signal["id"],
                        "reason": "NO_NONOVERLAPPING_ENTRY_IN_MATCH_STRATUM",
                    })
                    continue
                candidate = matches[rng.randrange(len(matches))]
                pools[key].remove(candidate)
                entry_index = by_time[candidate["entryAt"]]
                exit_index = entry_index + duration
                chosen_times.add(candidate["entryAt"])
                accepted_intervals.append((candidate["entryAt"], rows[exit_index]["time"]))
                matched.append(_evaluate_trade(
                    f"control-{draw_index + 1}-{signal['id']}",
                    entry_index, exit_index, signal["directionSign"],
                    rows, funding, coverage, quotes, "MATCHED_DURATION",
                ) | {"matchedSignalId": signal["id"]})
        output.append({
            "draw": draw_index + 1,
            "matched": len(matched),
            "unmatched": unmatched,
            "base": _distribution(matched, "netUSDT"),
            "stress": _distribution(matched, "stressNetUSDT"),
            "trades": matched,
        })
    return output


def _missing_inputs(payload):
    missing = []
    candles = payload.get("candles") if isinstance(payload, dict) else None
    for asset in ASSETS:
        if not isinstance(candles, dict) or not isinstance(candles.get(asset), list):
            missing.append(f"candles.{asset}")
        funding = payload.get("funding", {}) if isinstance(payload, dict) else {}
        if not isinstance(funding, dict) or not isinstance(funding.get(asset), list):
            missing.append(f"funding.{asset}")
        proof = payload.get("fundingCoverage", {}) if isinstance(payload, dict) else {}
        if not isinstance(proof, dict) or not isinstance(proof.get(asset), dict):
            missing.append(f"fundingCoverage.{asset}")
    return missing


def replay(payload, *, seed=CONTROL_SEED, control_draws=CONTROL_DRAWS):
    if not isinstance(payload, dict):
        raise ValueError("INPUT_MUST_BE_OBJECT")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("INVALID_CONTROL_SEED")
    if isinstance(control_draws, bool) or not isinstance(control_draws, int) or control_draws < 1:
        raise ValueError("INVALID_CONTROL_DRAW_COUNT")
    missing_inputs = _missing_inputs(payload)
    if missing_inputs:
        return {
            "ruleset": RULESET,
            "status": "INCONCLUSIVE_MISSING_INPUTS",
            "missingInputs": missing_inputs,
            "signalTrades": [],
            "controls": [],
        }
    parsed = {asset: _parse_candles(payload["candles"][asset], asset) for asset in ASSETS}
    funding, coverage, quotes = {}, {}, {}
    for asset in ASSETS:
        funding[asset], coverage[asset] = _parse_funding(payload, asset)
        quotes[asset] = _parse_quotes(payload, asset)
    timestamps = sorted(set(parsed[BTC]) & set(parsed[ETH]))
    rows = [
        {"time": at, BTC: parsed[BTC][at], ETH: parsed[ETH][at]}
        for at in timestamps
    ]
    candidates = []
    signal_trades = []
    active = None
    previous_z = None
    contiguous = 0
    last_time = None
    for index, row in enumerate(rows):
        at = row["time"]
        if last_time is not None and at - last_time != BAR_MS:
            contiguous = 0
            previous_z = None
            if active is not None:
                signal_trades.append(_incomplete_trade(
                    active["id"], active["entryAt"], active["directionSign"], "GAP_DURING_TRADE"
                ))
                active = None
        contiguous += 1
        last_time = at
        if not EVALUATION_START_MS <= at < EVALUATION_END_MS:
            continue
        feature = _features(rows, index, contiguous - 1)
        if feature is not None:
            decision_at = at + BAR_MS
            entry_index = index + 1
            if (
                not _in_excluded_block(decision_at)
                and EVALUATION_START_MS <= decision_at < EVALUATION_END_MS
                and entry_index < len(rows)
                and rows[entry_index]["time"] == decision_at
                and not _overlaps_excluded(decision_at, decision_at + DAY_MS)
                and rows[entry_index][BTC]["open"] > 0
                and rows[entry_index][ETH]["open"] > 0
            ):
                if all(
                    row[asset]["quoteVolume"] >
                    median(previous[asset]["quoteVolume"] for previous in rows[index - VOLUME_LOOKBACK_BARS:index])
                    for asset in ASSETS
                ):
                    candidates.append({
                        "entryAt": decision_at,
                        "dateBlock": _block(decision_at),
                        "utcHour": datetime.fromtimestamp(decision_at / 1000, timezone.utc).hour,
                        "liquidityStratum": feature["liquidityStratum"],
                    })

        if active is not None:
            if feature is not None and abs(feature["z"]) < EXIT_Z:
                exit_reason = "MEAN_REVERSION"
            elif at + BAR_MS - active["entryAt"] >= DAY_MS:
                exit_reason = "TIME_24H"
            else:
                exit_reason = None
            if exit_reason:
                exit_index = index + 1
                if (
                    exit_index >= len(rows)
                    or rows[exit_index]["time"] != at + BAR_MS
                    or rows[exit_index]["time"] >= EVALUATION_END_MS
                    or _overlaps_excluded(active["entryAt"], at + BAR_MS)
                ):
                    signal_trades.append(_incomplete_trade(
                        active["id"], active["entryAt"], active["directionSign"], "MISSING_EXIT_OBSERVATION"
                    ))
                else:
                    signal_trades.append(_evaluate_trade(
                        active["id"], active["entryIndex"], exit_index, active["directionSign"],
                        rows, funding, coverage, quotes, exit_reason,
                    ) | {
                        "signalAt": active["signalAt"],
                        "entryZ": active["entryZ"],
                        "dateBlock": active["dateBlock"],
                        "utcHour": active["utcHour"],
                        "liquidityStratum": active["liquidityStratum"],
                        "directionSign": active["directionSign"],
                    })
                active = None
            previous_z = feature["z"] if feature is not None else None
            continue

        if feature is None:
            previous_z = None
            continue
        z = feature["z"]
        crossing = previous_z is not None and abs(z) > ENTRY_Z and abs(previous_z) <= ENTRY_Z
        previous_z = z
        if (
            crossing
            and all(value > 1.0 for value in feature["volumeRatios"].values())
            and index + 1 < len(rows)
            and rows[index + 1]["time"] == at + BAR_MS
            and rows[index + 1]["time"] < EVALUATION_END_MS
        ):
            entry_at = at + BAR_MS
            if not _overlaps_excluded(entry_at, entry_at + DAY_MS):
                direction = 1 if z > 0 else -1
                signal_trades.append({
                    "id": f"signal-{_candidate_id(entry_at)}",
                    "signalAt": entry_at,
                    "entryAt": entry_at,
                    "entryIndex": index + 1,
                    "entryZ": z,
                    "dateBlock": _block(entry_at),
                    "utcHour": datetime.fromtimestamp(entry_at / 1000, timezone.utc).hour,
                    "liquidityStratum": feature["liquidityStratum"],
                    "directionSign": direction,
                })
                active = signal_trades.pop()

    if active is not None:
        signal_trades.append(_incomplete_trade(
            active["id"], active["entryAt"], active["directionSign"], "NO_COMPLETED_EXIT_IN_INPUT"
        ))

    completed = []
    for trade in signal_trades:
        if trade.get("exitAt") is not None:
            completed.append(trade)
    controls = _control_draws(
        completed, candidates, rows, funding, coverage, quotes, seed, control_draws
    )
    signal_base = _distribution(completed, "netUSDT")
    signal_stress = _distribution(completed, "stressNetUSDT")
    control_base_trades = [trade for draw in controls for trade in draw["trades"]]
    control_stress_trades = control_base_trades
    complete_signal = [trade for trade in completed if trade["costEvidenceComplete"]]
    signal_by_id = {trade["id"]: trade for trade in completed}
    complete_blocks = sorted({_block(trade["entryAt"]) for trade in complete_signal})
    base_deltas = []
    stress_deltas = []
    base_drawdown_deltas = []
    stress_drawdown_deltas = []
    for draw in controls:
        draw_base_deltas = []
        draw_stress_deltas = []
        for control in draw["trades"]:
            signal = signal_by_id[control["matchedSignalId"]]
            if signal.get("netUSDT") is not None and control.get("netUSDT") is not None:
                delta = signal["netUSDT"] - control["netUSDT"]
                base_deltas.append(delta)
                draw_base_deltas.append(delta)
            if signal.get("stressNetUSDT") is not None and control.get("stressNetUSDT") is not None:
                delta = signal["stressNetUSDT"] - control["stressNetUSDT"]
                stress_deltas.append(delta)
                draw_stress_deltas.append(delta)
        if draw_base_deltas:
            base_drawdown_deltas.append(
                signal_base["maxDrawdownUSDT"] - draw["base"]["maxDrawdownUSDT"]
                if signal_base["maxDrawdownUSDT"] is not None
                and draw["base"]["maxDrawdownUSDT"] is not None else None
            )
        if draw_stress_deltas:
            stress_drawdown_deltas.append(
                signal_stress["maxDrawdownUSDT"] - draw["stress"]["maxDrawdownUSDT"]
                if signal_stress["maxDrawdownUSDT"] is not None
                and draw["stress"]["maxDrawdownUSDT"] is not None else None
            )
    controls_sufficient = bool(controls) and all(
        draw["base"]["count"] >= 100 and draw["stress"]["count"] >= 100
        for draw in controls
    )
    gate = {
        "minimumDistinctCompletedSignalEntries": 100,
        "distinctCompletedSignalEntriesWithCostEvidence": len({
            trade["entryAt"] for trade in complete_signal
        }),
        "multipleTimeBlocks": len(complete_blocks) >= 2,
        "timeBlocks": complete_blocks,
        "allControlDrawsHaveAtLeast100CompleteMatches": controls_sufficient,
        "pass": (
            len({trade["entryAt"] for trade in complete_signal}) >= 100
            and len(complete_blocks) >= 2
            and controls_sufficient
        ),
    }
    return {
        "ruleset": RULESET,
        "status": "COMPARISON_ELIGIBLE" if gate["pass"] else "INCONCLUSIVE_LOW_COVERAGE",
        "frozenEvaluation": {
            "start": "2020-01-01T00:00:00Z",
            "endExclusive": "2026-12-01T00:00:00Z",
            "excludedBlocks": [
                ["2026-10-20T00:00:00Z", "2026-11-03T00:00:00Z"],
                ["2026-11-03T00:00:00Z", "2026-11-17T00:00:00Z"],
            ],
        },
        "assumptions": {
            "volatility": "population standard deviation of prior 120 log-ratios",
            "proxy": "synchronized candle open; exact-time bid/ask used when supplied",
            "proxyHalfSpreadBpsPerFill": PROXY_HALF_SPREAD_BPS_PER_FILL,
            "baseImpactBpsPerFill": BASE_IMPACT_BPS_PER_FILL,
            "stressImpactBpsPerFill": STRESS_TOTAL_IMPACT_BPS_PER_FILL,
            "stressImpactIsTotalPerFill": True,
            "feeBpsPerFill": FEE_BPS_PER_FILL,
            "observedFeesOrExecutionCosts": False,
            "quotesAbsentAre": "explicit candle-open proxy fills, not zero spread or observed quotes",
        },
        "controlPolicy": {
            "seed": seed,
            "draws": control_draws,
            "match": "calendar month, UTC hour, direction, liquidity stratum, and exact duration distribution",
            "noOverlapOrDuplicateWithinDraw": True,
        },
        "signalCounts": {
            "entries": len(signal_trades),
            "completed": len(completed),
            "completedWithCostEvidence": len(complete_signal),
        },
        "signalDistributions": {
            "afterCostsAndFunding": signal_base,
            "stressAfterCostsAndFunding": signal_stress,
        },
        "controlDistributions": {
            "afterCostsAndFunding": {
                **_value_distribution([
                    trade["netUSDT"] for trade in control_base_trades
                    if trade.get("netUSDT") is not None
                ]),
                "maxDrawdownUSDT": None,
            },
            "stressAfterCostsAndFunding": {
                **_value_distribution([
                    trade["stressNetUSDT"] for trade in control_stress_trades
                    if trade.get("stressNetUSDT") is not None
                ]),
                "maxDrawdownUSDT": None,
            },
            "drawdownUSDTByDraw": [
                draw["base"]["maxDrawdownUSDT"] for draw in controls
            ],
            "stressDrawdownUSDTByDraw": [
                draw["stress"]["maxDrawdownUSDT"] for draw in controls
            ],
            "meanMaxDrawdownUSDT": (
                sum(
                    draw["base"]["maxDrawdownUSDT"] for draw in controls
                    if draw["base"]["maxDrawdownUSDT"] is not None
                ) / sum(draw["base"]["maxDrawdownUSDT"] is not None for draw in controls)
                if any(draw["base"]["maxDrawdownUSDT"] is not None for draw in controls)
                else None
            ),
            "meanStressMaxDrawdownUSDT": (
                sum(
                    draw["stress"]["maxDrawdownUSDT"] for draw in controls
                    if draw["stress"]["maxDrawdownUSDT"] is not None
                ) / sum(draw["stress"]["maxDrawdownUSDT"] is not None for draw in controls)
                if any(draw["stress"]["maxDrawdownUSDT"] is not None for draw in controls)
                else None
            ),
        },
        "signalMinusControl": {
            "afterCostsAndFundingUSDT": _value_distribution(base_deltas),
            "stressAfterCostsAndFundingUSDT": _value_distribution(stress_deltas),
            "maxDrawdownDeltaUSDTByDraw": base_drawdown_deltas,
            "stressMaxDrawdownDeltaUSDTByDraw": stress_drawdown_deltas,
        },
        "gate": gate,
        "signalTrades": signal_trades,
        "controlDraws": controls,
        "quoteEvidence": {
            "observedFills": sum(
                4 - trade.get("quoteFallbackFills", 4) for trade in completed
            ),
            "proxyFallbackFills": sum(trade.get("quoteFallbackFills", 4) for trade in completed),
            "actualQuoteDataSupplied": any(bool(quotes[asset]) for asset in ASSETS),
        },
        "fundingEvidence": {
            asset: {
                "completeCoverageSupplied": coverage[asset] is not None,
                "source": coverage[asset].get("source") if coverage[asset] else None,
                "settlementRecords": len(funding[asset]),
            }
            for asset in ASSETS
        },
        "executionImpact": False,
        "collection": False,
        "scheduling": False,
        "venueOrders": False,
    }
