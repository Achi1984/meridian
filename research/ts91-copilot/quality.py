"""Offline reference for TS81-style observations; all times are UTC Unix ms.

The first scheduled run by start time owns its slot, including any gaps.
Duplicate and manual runs cannot repair it. Sealed results remain unchanged
within the ledger, and are not returns or evidence of fills. Persist the ledger
or its results separately if they must survive a process restart.
"""

from copy import deepcopy

SLOT = 15 * 60 * 1000
DEADLINE = 5 * 60 * 1000
INSTRUMENTS = ("ALGO-USDT-SWAP", "WLD-USDT-SWAP")


def _integer(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _book_time(value):
    if _integer(value):
        return value
    if isinstance(value, str) and len(value) <= 20 and value.isascii() and value.isdecimal():
        return int(value)
    return None


def _quality(observation, run_start, slot, instrument, as_of):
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
    if received > as_of:
        return "missing"
    if not slot <= run_start <= started <= request <= measured <= received:
        return "invalid_order"
    if received > slot + DEADLINE:
        return "late"
    return "usable"


def _snapshot(rows, start, stop, as_of):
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
        if not start <= run_start < stop or run_start > as_of:
            continue
        if row["source"] != "schedule":
            manual += 1
            continue
        slot = run_start // SLOT * SLOT
        result = slots[slot]
        if result["run_start"] is not None:
            duplicates += 1
            if run_start == result["run_start"]:
                result["instruments"] = dict.fromkeys(INSTRUMENTS, "ambiguous_duplicate")
            continue
        result["run_start"] = run_start
        observations = row.get("observations")
        if not isinstance(observations, dict):
            observations = {}
        result["instruments"] = {
            instrument: _quality(observations.get(instrument), run_start, slot, instrument, as_of)
            for instrument in INSTRUMENTS
        }
    return {"slots": slots, "duplicates": duplicates, "other_runs": manual}


class QualityLedger:
    """Seal complete UTC slots once using TS81-shaped observations.

    as_of is a local UTC Unix-ms time at or after the final slot's deadline.
    Later inputs cannot change sealed slot results; counters describe only the
    inputs to the current call. Equal-start scheduled runs are ambiguous.
    """

    def __init__(self):
        self._slots = {}

    def seal(self, rows, start, stop, as_of):
        if not _integer(as_of) or not _integer(stop) or as_of < stop - SLOT + DEADLINE:
            raise ValueError("cannot seal before the last slot deadline")
        result = _snapshot(rows, start, stop, as_of)
        for slot, outcome in result["slots"].items():
            if slot not in self._slots:
                self._slots[slot] = deepcopy(outcome)
            result["slots"][slot] = deepcopy(self._slots[slot])
        return result
