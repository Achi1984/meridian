"""One offline BTCUSDT spot cycle. No broker, balances, network or orders."""
from dataclasses import asdict, dataclass
import hashlib
import json

DAY = 86400
WINDOW = 228
VERSION = "BTCUSDT-spot-utc-v1"


@dataclass(frozen=True)
class Snapshot:
    rows: list  # (day start UTC seconds, close cents, minute count)
    known_at: int  # when this snapshot was available, UTC seconds
    source: str = "BTCUSDT-spot"
    verified: bool = False


@dataclass(frozen=True)
class Decision:
    status: str
    base: str | None = None
    phase: str | None = None
    action: str = "BLOCK_NEW_ENTRIES"


def problem(snapshot, cutoff):
    if type(cutoff) is not int or cutoff <= WINDOW * DAY:
        return "invalid_clock"
    if not isinstance(snapshot, Snapshot) or snapshot.source != "BTCUSDT-spot":
        return "wrong_source"
    if snapshot.verified is not True:
        return "unverified"
    boundary = cutoff // DAY * DAY
    if type(snapshot.known_at) is not int or not boundary <= snapshot.known_at <= cutoff:
        return "unavailable"
    if type(snapshot.rows) is not list or len(snapshot.rows) != WINDOW:
        return "coverage"
    for i, row in enumerate(snapshot.rows):
        if type(row) is not tuple or len(row) != 3 or any(type(x) is not int for x in row):
            return "schema"
        start, cents, minutes = row
        if start != boundary - (WINDOW - i) * DAY:
            return "calendar"
        if cents <= 0 or minutes != 1440:
            return "invalid_bar"
    return None


def decide(snapshot, cutoff):
    error = problem(snapshot, cutoff)
    if error:
        return Decision(error)
    p = [row[1] for row in snapshot.rows]
    total = sum(p[-200:])
    above, rising = p[-1] * 200 > total, total > sum(p[:200])
    base = ("oben" if above else "unten") + ("+" if rising else "-")
    path = sum(abs(a - b) for a, b in zip(p[-21:-1], p[-20:], strict=True))
    if 10 * p[-1] <= 9 * max(p[-7:]):
        phase = "stress"
    elif 5 * abs(p[-1] - p[-21]) <= path:
        phase = "range"
    else:
        phase = {"oben+": "up", "oben-": "recovery",
                 "unten+": "correction", "unten-": "down"}[base]
    # No strategy has clearance. No instruction to close existing positions.
    return Decision("observed", base, phase)


def record(db, snapshot, cutoff):
    """Persist only verified observations. A conflicting revision is never traded."""
    result = decide(snapshot, cutoff)
    if result.status != "observed":
        return result
    key = cutoff // DAY * DAY
    payload = json.dumps(snapshot.rows, separators=(",", ":")).encode()
    digest = hashlib.sha256(payload).hexdigest()
    value = json.dumps(asdict(result), sort_keys=True)
    with db:
        db.execute("""CREATE TABLE IF NOT EXISTS cycles(
            model TEXT, boundary INTEGER, digest TEXT, observation TEXT,
            PRIMARY KEY(model,boundary))""")
        db.execute("INSERT OR IGNORE INTO cycles VALUES(?,?,?,?)",
                   (VERSION, key, digest, value))
        saved = db.execute("SELECT digest,observation FROM cycles WHERE model=? AND boundary=?",
                           (VERSION, key)).fetchone()
        if saved != (digest, value):
            return Decision("conflicting_history")
    return result
