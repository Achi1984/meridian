"""Offline reference for TS81-style observations; all times are UTC Unix ms.

The first scheduled run by start time owns its slot, including any gaps.
Duplicate and manual runs cannot repair it. Results are snapshots, not returns
or evidence of fills. The caller must retain a result rather than recompute it
with subsequently discovered runs if an immutable historical record is needed.
"""

SLOT = 15 * 60 * 1000
DEADLINE = 5 * 60 * 1000
INSTRUMENTS = ("ALGO-USDT-SWAP", "WLD-USDT-SWAP")


def _integer(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _book_time(value):
    if _integer(value):
        return value
    if isinstance(value, str) and value.isascii() and value.isdecimal():
        return int(value)
    return None


def _quality(observation, run_start, slot, instrument):
    if not isinstance(observation, dict) or observation.get("usable") is not True:
        return "missing"
    raw = observation.get("raw")
    if not isinstance(raw, dict) or raw.get("instrument") != instrument:
        return "missing"
    book = raw.get("book")
    if not isinstance(book, dict):
        return "missing"
    started, request, received = (raw.get(k) for k in ("started", "request", "received"))
    measured = _book_time(book.get("ts"))
    if not all(_integer(t) for t in (started, request, measured, received)):
        return "missing"
    if not slot <= run_start <= started <= request <= measured <= received:
        return "invalid_order"
    if received > slot + DEADLINE:
        return "late"
    return "usable"


def quality(rows, start, stop):
    """Assess scheduled slots in [start, stop); stop and start are UTC grid boundaries.

    Inputs follow TS81's start/source/observations and raw book/received format.
    Rows with the same start retain their input order; the first owns the slot.
    """
    if not _integer(start) or not _integer(stop) or start % SLOT or stop % SLOT or start >= stop:
        raise ValueError("range must consist of complete UTC quarter hours")
    rows = list(rows)
    for row in rows:
        if not isinstance(row, dict) or not _integer(row.get("start")) or not isinstance(row.get("source"), str):
            raise ValueError("each run needs an integer start and a source")
    slots = {
        slot: {"run_start": None, "instruments": {instrument: "missing" for instrument in INSTRUMENTS}}
        for slot in range(start, stop, SLOT)
    }
    duplicates = manual = 0
    for row in sorted(rows, key=lambda row: row["start"]):
        run_start = row["start"]
        if not start <= run_start < stop:
            continue
        if row["source"] != "schedule":
            manual += 1
            continue
        slot = run_start // SLOT * SLOT
        result = slots[slot]
        if result["run_start"] is not None:
            duplicates += 1
            continue
        result["run_start"] = run_start
        observations = row.get("observations")
        if not isinstance(observations, dict):
            observations = {}
        result["instruments"] = {
            instrument: _quality(observations.get(instrument), run_start, slot, instrument)
            for instrument in INSTRUMENTS
        }
    return {"slots": slots, "duplicates": duplicates, "other_runs": manual}
