"""Synthetic, offline reservation reference; not an execution or budget model.

Times are arbitrary comparable integer ticks. Exit model_time is the confirmed
model end (for WLD, the end of the exit bar), not an intrabar fill time.
"""

ARMS = ("WLD", "ALGO-120", "ALGO-240")


def reservations(reports):
    """Reserve at model entry; release only strictly after the first exit report.

    An absent exit remains reserved. Repeated reports of the same event may
    arrive later but cannot change its model time, direction, or first receipt.
    Rejected entries are never queued or retried.
    """
    entries = {}
    exits = {}
    for arm, action, start, model_time, side, received in reports:
        if (arm not in ARMS or action not in ("entry", "exit")
                or type(start) is not int or type(model_time) is not int
                or type(received) is not int or type(side) is not int
                or side not in (-1, 1) or received < model_time
                or (action == "entry" and model_time != start)
                or (action == "exit" and model_time < start)):
            raise ValueError("invalid event or clock")
        key = (arm, start)
        event = (model_time, side)
        target = entries if action == "entry" else exits
        if key in target:
            previous, first_receipt = target[key]
            if previous != event:
                raise ValueError("conflicting event")
            target[key] = (event, min(first_receipt, received))
        else:
            target[key] = (event, received)

    for key, ((_, side), _) in exits.items():
        if key not in entries or entries[key][0][1] != side:
            raise ValueError("exit without matching entry")

    active = {}
    history = []
    starts = sorted({start for _, start in entries})
    for now in starts:
        active = {
            key: known for key, known in active.items()
            if known is None or known >= now
        }
        candidates = sorted(key for key in entries if key[1] == now)
        occupied = {("ALGO" if arm.startswith("ALGO-") else arm)
                    for arm, _ in active}
        accepted = []
        blocked = []
        for key in candidates:
            asset = "ALGO" if key[0].startswith("ALGO-") else key[0]
            if asset in occupied:
                blocked.append(key)
            else:
                accepted.append(key)
        # All ALGO candidates in this batch share the same lot.
        for key in accepted:
            active[key] = exits[key][1] if key in exits else None
        history.append({
            "time": now,
            "accepted": tuple(accepted),
            "blocked": tuple(blocked),
            "active": tuple(sorted(active)),
        })
    return history
