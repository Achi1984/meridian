"""Prospective paired paper exits; no orders or changes to the primary account."""
import copy
import math
import time

INTERVAL = 60_000
FEE = 0.0008
PROTOCOL = {"version": 1, "intervalMs": INTERVAL, "feePerSide": FEE,
            "quote": "OKX BTC-USDT-SWAP bid for long, ask for short",
            "funding": "unknown", "coverage": "sampled only"}


def position_id(pos):
    return "BTC-USDT-SWAP:" + str(pos["signalClose"]) + ":" + str(pos["observedAt"])


def register(bot, now):
    study = bot.get("tp1ShadowStudy")
    if study is None:
        study = {"registeredAt": now, "protocol": copy.deepcopy(PROTOCOL),
                 "eligiblePositionId": None, "cohorts": []}
        bot["tp1ShadowStudy"] = study
        return False
    if (not isinstance(study, dict) or study.get("protocol") != PROTOCOL
            or not isinstance(study.get("registeredAt"), int)
            or not isinstance(study.get("cohorts"), list)):
        raise ValueError("invalid shadow registration")
    return True


def _pnl(cohort, fill):
    sign = 1 if cohort["side"] == "long" else -1
    entry, price = cohort["entry"], fill["price"]
    return cohort["quantity"] * fill["fraction"] * (
        sign * (price-entry) - FEE * (entry+price))


def _comparison(c):
    primary, shadow = c["primaryFills"], c["shadowFills"]
    c["comparison"] = {"status": "unmatched", "funding": "unknown",
                       "gapped": c["coverage"]["missed"] > 0}
    if not c.get("primaryClosed") or c["status"] != "closed":
        c["comparison"]["reason"] = "remainder_open"
        return
    if any(not (isinstance(f.get("fraction"), (int, float))
                and isinstance(f.get("price"), (int, float))
                and math.isfinite(f["fraction"]) and math.isfinite(f["price"])
                and f["fraction"] > 0 and f["price"] > 0)
           for fills in (primary, shadow) for f in fills):
        c["comparison"]["reason"] = "invalid_fill"
        return
    fractions = [sum(f["fraction"] for f in fills) for fills in (primary, shadow)]
    if not all(abs(value-c["baselineRemaining"]) < 1e-8 for value in fractions):
        c["comparison"]["reason"] = "remainder_quantity_mismatch"
        return
    p, s = (sum(_pnl(c, fill) for fill in fills) for fills in (primary, shadow))
    c["comparison"].update(status="matched", primaryNetBeforeFundingUSDT=p,
                           shadowNetBeforeFundingUSDT=s, differenceUSDT=s-p)


def after_primary(bot, old_position, registered_before, decision_at=None):
    study = bot["tp1ShadowStudy"]
    pos = bot.get("position")
    if old_position is None and pos is not None and registered_before:
        study["eligiblePositionId"] = position_id(pos)
    if old_position is None:
        return
    pid = position_id(old_position)
    if pid != study.get("eligiblePositionId"):
        return
    fills = old_position.get("fills", [])
    cohort = next((c for c in study["cohorts"] if c["id"] == pid), None)
    if cohort is None and pos is not None and any(f["reason"] == "tp1" for f in fills):
        stop_at = max(pos["markAt"], decision_at if decision_at is not None else pos["markAt"])
        cohort = dict(id=pid, side=pos["side"], entry=pos["entry"], quantity=pos["quantity"],
                      baselineFills=copy.deepcopy(fills), baselineRemaining=pos["remaining"],
                      stop=pos["stop"], stopEffectiveAt=stop_at,
                      shadowRemaining=pos["remaining"], status="open",
                      primaryFills=[], shadowFills=[], primaryClosed=False,
                      nextDue=pos["markAt"]+INTERVAL,
                      coverage=dict(expected=0, observed=0, missed=0, records=[]))
        study["cohorts"].append(cohort)
    if cohort is None:
        if pos is None:
            study["eligiblePositionId"] = None
        return
    baseline = cohort["baselineFills"]
    new_primary = fills[len(baseline):]
    previous_primary = cohort["primaryFills"]
    if (fills[:len(baseline)] != baseline
            or new_primary[:len(previous_primary)] != previous_primary
            or any(old_position.get(k) != cohort[k] for k in ("side", "entry", "quantity"))):
        cohort["integrityError"] = "primary_baseline_changed"
        cohort["comparison"] = {"status": "unmatched", "reason": "primary_baseline_changed",
                                "funding": "unknown"}
        return
    cohort["primaryFills"] = copy.deepcopy(new_primary)
    cohort["primaryClosed"] = pos is None
    if cohort["status"] == "open":
        already = len(cohort.get("mirroredPrimaryFills", []))
        new = cohort["primaryFills"][already:]
        for fill in new:
            fraction = fill["fraction"]
            if fraction > cohort["shadowRemaining"] + 1e-8:
                cohort["integrityError"] = "primary_fill_quantity_mismatch"
                break
            cohort["shadowFills"].append(copy.deepcopy(fill))
            cohort["shadowRemaining"] = round(cohort["shadowRemaining"]-fraction, 8)
            if not cohort["shadowRemaining"]:
                cohort["status"] = "closed"
        cohort["mirroredPrimaryFills"] = copy.deepcopy(cohort["primaryFills"])
        if pos is not None and pos["stop"] != cohort["stop"]:
            cohort["stop"] = pos["stop"]
            cohort["stopEffectiveAt"] = max(
                pos["markAt"], decision_at if decision_at is not None else pos["markAt"])
    if cohort.get("integrityError"):
        cohort["comparison"] = {"status": "unmatched", "reason": cohort["integrityError"],
                                "funding": "unknown"}
    else:
        _comparison(cohort)
    if pos is None:
        study["eligiblePositionId"] = None


def next_wake(study, now_seconds, target_seconds):
    dues = [c["nextDue"] for c in study.get("cohorts", [])
            if c.get("status") == "open" and not c.get("integrityError")]
    if not dues:
        return None
    wake = max(now_seconds + 1, (min(dues)+999)//1000)
    return wake if wake < target_seconds else None


def miss_overdue(bot, now):
    """Record overdue checks without attributing their cause."""
    study = bot.get("tp1ShadowStudy")
    if not study:
        return
    for c in study.get("cohorts", []):
        if c.get("status") != "open" or c.get("integrityError") or now < c["nextDue"]:
            continue
        due = c["nextDue"]
        count = (now-due)//INTERVAL+1
        c["nextDue"] = due+count*INTERVAL
        coverage = c["coverage"]
        coverage["expected"] += count
        coverage["missed"] += count
        coverage["records"].append({"status": "missed", "scheduledAt": due,
                                    "missedCount": count, "decisionAt": now,
                                    "reason": "no_observation"})
        _comparison(c)


def observe(bot, book, clock=None):
    clock = clock or (lambda: int(time.time()*1000))
    study = bot.get("tp1ShadowStudy")
    if not study:
        return
    register(bot, clock())
    for c in study["cohorts"]:
        now = clock()
        if c.get("status") != "open" or c.get("integrityError") or now < c["nextDue"]:
            continue
        due = c["nextDue"]
        skipped = (now-due)//INTERVAL
        slot = due + skipped*INTERVAL
        c["nextDue"] = slot+INTERVAL
        coverage = c["coverage"]
        coverage["expected"] += skipped+1
        coverage["missed"] += skipped
        record = {"scheduledAt": slot, "missedBefore": skipped}
        try:
            minimum = max(0, now-10_000, slot, c["stopEffectiveAt"])
            quote = book("BTC-USDT-SWAP", minimum)
            decided = clock()
            if not (minimum <= quote["at"] <= quote["observedAt"] <= decided
                    and decided-quote["at"] <= 10_000
                    and all(math.isfinite(quote[k]) and quote[k] > 0 for k in ("bid", "ask"))
                    and quote["bid"] <= quote["ask"]):
                raise ValueError("stale or invalid quote")
            record.update(status="observed", exchangeAt=quote["at"],
                          observedAt=quote["observedAt"], decisionAt=decided,
                          bid=quote["bid"], ask=quote["ask"])
            coverage["observed"] += 1
            price = quote["bid"] if c["side"] == "long" else quote["ask"]
            triggered = price <= c["stop"] if c["side"] == "long" else price >= c["stop"]
            record["decision"] = "stop" if triggered else "hold"
            if triggered:
                c["shadowFills"].append(dict(at=decided, price=price,
                                             fraction=c["shadowRemaining"], reason="stop"))
                c["shadowRemaining"] = 0
                c["status"] = "closed"
        except Exception as exc:
            record.update(status="missed", decisionAt=clock(), errorType=type(exc).__name__)
            coverage["missed"] += 1
        decision_at = record["decisionAt"]
        if decision_at >= c["nextDue"]:
            elapsed = (decision_at-c["nextDue"])//INTERVAL+1
            c["nextDue"] += elapsed*INTERVAL
            coverage["expected"] += elapsed
            coverage["missed"] += elapsed
            record["missedDuringRequest"] = elapsed
        coverage["records"].append(record)
        _comparison(c)
