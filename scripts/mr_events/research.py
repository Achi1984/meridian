"""Public research snapshots only. No account or execution dependencies."""
import json
import math
import time
from datetime import date, datetime
from pathlib import Path
from urllib.request import Request, urlopen

from archive import connect, ingest, as_of

TOKEN = "https://tokenunlocks.org/api/"
BINANCE = ("https://www.binance.com/bapi/composite/v1/public/cms/article/list/query"
           "?type=1&pageNo=1&pageSize=20&catalogId=")
URLS = {
    "okx": "https://www.okx.com/api/v5/support/announcements",
    "binance_new": BINANCE + "48",
    "binance_delist": BINANCE + "161",
    "calendar": TOKEN + "unlocks.json",
    "changes": TOKEN + "supply-events.json",
}


def fetch(url):
    headers = {"User-Agent": "MeridianResearch/1.0", "Accept": "application/json",
               "Accept-Language": "en-US"}
    with urlopen(Request(url, headers=headers), timeout=20) as res:
        return json.loads(res.read(32_000_000))


def number(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError("invalid supply")
    return value


def parse(feed, data, now, supply=None):
    if feed == "okx":
        if data["code"] != "0":
            raise ValueError("OKX rejected request")
        for r in data["data"][0]["details"]:
            if not r["url"].startswith("https://www.okx.com/") or not r["title"]:
                raise ValueError("invalid announcement")
            yield r["url"], dict(kind="notice", source=r["url"], title=r["title"],
                                 category=r["annType"], published_ms=int(r["pTime"]))
    elif feed.startswith("binance_"):
        if data["code"] != "000000":
            raise ValueError("Binance rejected request")
        for group in data["data"]["catalogs"]:
            if str(group["catalogId"]) != URLS[feed].split("=")[-1]:
                raise ValueError("wrong catalog")
            for r in group["articles"]:
                if not r["code"].isalnum() or not r["title"]:
                    raise ValueError("invalid article")
                yield r["code"], dict(kind="notice", title=r["title"],
                                      category=group["catalogName"],
                                      published_ms=int(r["releaseDate"]),
                                      source="https://www.binance.com/en/support/announcement/detail/" + r["code"])
    else:
        if feed == "calendar":
            updated = datetime.fromisoformat(data["updated"].replace("Z", "+00:00"))
            if not updated.tzinfo or not 0 <= now - updated.timestamp() <= 172800:
                raise ValueError("stale or future calendar")
            data = data["events"]
        for r in data:
            day = date.fromisoformat(r["date"]).isoformat()
            if not r["id"] or not r["symbol"]:
                raise ValueError("missing token identity")
            key = r["id"] + ":" + day
            row = dict(day=day, token=r["id"], symbol=r["symbol"], source=URLS[feed])
            if feed == "calendar":
                ratio = r.get("pctCirc")
                amount = number(r["amount"])
                circ = (supply or {}).get(r["id"])
                if circ and ratio is not None and not math.isclose(
                        amount / number(circ), number(ratio), rel_tol=0.001, abs_tol=1e-12):
                    raise ValueError("unexpected pctCirc unit")
                row.update(kind="scheduled_unlock", amount=amount,
                           raw_pctCirc=ratio, circulating=circ,
                           pct_of_circulating=None if ratio is None else 100 * number(ratio))
            else:
                before, after = number(r["from"]), number(r["to"])
                row.update(kind="reported_supply_change", before=before, after=after,
                           pct_change=100*(after-before)/before if before else None)
            yield key, row


def capture(db, feed, data, now, supply=None):
    records = list(parse(feed, data, now, supply))
    if feed == "calendar" and records:
        present = {key for key, _ in records}
        for old in as_of(db, now):
            if (old["feed"] == feed and old["kind"] == "scheduled_unlock"
                    and old["identity"] not in present):
                records.append((old["identity"], dict(kind="no_longer_listed", day=old["day"],
                                                       token=old["token"], symbol=old["symbol"],
                                                       source=URLS[feed])))
    ingest(db, feed, now, records)


def run(out, read=fetch):
    out.mkdir(exist_ok=True)
    db = connect(out / "events.db")
    status = {}
    for feed, url in URLS.items():
        try:
            data = read(url)
            supply = None
            if feed == "calendar":
                tokens = read(TOKEN + "tokens.json")
                if tokens["updated"] != data["updated"]:
                    raise ValueError("different token and calendar snapshot")
                supply = {t["id"]: t["circulating"] for t in tokens["tokens"]}
            now = int(time.time())
            capture(db, feed, data, now, supply)
            count = db.execute("SELECT records FROM checks WHERE feed=? AND observed=?",
                               (feed, now)).fetchone()[0]
            status[feed] = dict(observed=now, records=count)
        except Exception as exc:
            now = int(time.time())
            error = type(exc).__name__ + " " + str(exc)[:120]
            with db:
                db.execute("INSERT OR REPLACE INTO checks VALUES(?,?,NULL,?)",
                           (feed, now, error))
            status[feed] = dict(observed=now, error=error)
        print("MR", feed, repr(status[feed]))
    rows = list(as_of(db, int(time.time())))
    db.close()
    with (out / "events.jsonl").open("w") as f:
        for row in rows:
            f.write(json.dumps(row, allow_nan=False) + "\n")
    (out / "status.json").write_text(json.dumps(status, indent=2))
    if all("error" in s for s in status.values()):
        raise RuntimeError("no usable feeds")
    if any("error" in s for s in status.values()):
        print("::warning::Incomplete MR capture; inspect status.json")


if __name__ == "__main__":
    run(Path("out"))
