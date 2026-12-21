"""Append-only observations. All clocks UTC epoch seconds, dates UTC days."""
import hashlib
import json
import sqlite3


def connect(path):
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS events (
            feed TEXT, identity TEXT, observed INTEGER, digest TEXT,
            payload TEXT NOT NULL, PRIMARY KEY(feed,identity,observed)
        );
        CREATE TABLE IF NOT EXISTS checks (
            feed TEXT, observed INTEGER, records INTEGER, error TEXT,
            PRIMARY KEY(feed,observed)
        );
    """)
    return db


def ingest(db, feed, observed, records):
    unique = {}
    for key, row in records:
        raw = json.dumps(row, sort_keys=True, allow_nan=False)
        if not key or unique.setdefault(key, raw) != raw:
            raise ValueError("ambiguous identity")
    if not unique:
        raise ValueError("empty snapshot")
    with db:
        for key, raw in unique.items():
            previous = db.execute(
                "SELECT observed,digest FROM events WHERE feed=? AND identity=? "
                "ORDER BY observed DESC LIMIT 1", (feed, key)).fetchone()
            digest = hashlib.sha256(raw.encode()).hexdigest()
            if previous:
                if previous[0] > observed:
                    raise ValueError("time reversal")
                if previous[1] == digest:
                    continue
            db.execute("INSERT INTO events VALUES(?,?,?,?,?)",
                       (feed, key, observed, digest, raw))
        db.execute("INSERT OR REPLACE INTO checks VALUES(?,?,?,NULL)",
                   (feed, observed, len(unique)))


def as_of(db, cutoff):
    health = dict(db.execute("""
        SELECT feed,error IS NOT NULL FROM checks c WHERE observed=(
            SELECT MAX(observed) FROM checks WHERE feed=c.feed AND observed<=?)
    """, (cutoff,)))
    sql = """
        SELECT feed,identity,first,observed,payload FROM (
            SELECT *,MIN(observed) OVER w AS first,MAX(observed) OVER w AS latest
            FROM events WHERE observed<=?
            WINDOW w AS (PARTITION BY feed,identity)
        ) WHERE observed=latest ORDER BY feed,identity
    """
    for feed, key, first, seen, raw in db.execute(sql, (cutoff,)):
        yield dict(json.loads(raw), feed=feed, identity=key, first_seen=first,
                   version_seen=seen, feed_failed=health.get(feed, True))
