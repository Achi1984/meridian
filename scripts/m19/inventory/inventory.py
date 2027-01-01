"""M19.01, .03, .04 — offline only, frozen MQ10 and MQ07 snapshots."""
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal
from itertools import combinations
from pathlib import Path
from zoneinfo import ZoneInfo

VIENNA = ZoneInfo("Europe/Vienna")


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def guard(now=None):
    check((now or datetime.now(VIENNA)).astimezone(VIENNA).year < 2027, "2027 locked")


def stamp(s):
    t = datetime.strptime(s, "%d.%m.%Y %H:%M")
    check(t.year < 2027, "date locked")
    return t.isoformat(timespec="minutes")


def index(rows):
    by_key = {(r["Gruppe"], r["Konto"]): r for r in rows}
    check(len(by_key) == len(rows) > 0, "duplicate or empty inventory")
    return by_key


def pairs(rows, claims):
    expected = set(combinations(sorted(claims), 2))
    hits = Counter()
    by_id = defaultdict(Counter)
    edges = []
    for row in rows:
        i, j = int(row["i"]), int(row["j"])
        check((i, j) in expected, "unknown or repeated pair")
        expected.remove((i, j))
        flags = {k: int(row[k]) for k in ("exact", "utc_hour", "same_asset_side_ms",
                                           "opposite_asset_side_ms", "identical")}
        check(min(flags.values()) >= 0 and flags["identical"] <= 1, "invalid overlap")
        check((j in claims[i]) == (i in claims[j]) == bool(flags["identical"]), "ID mismatch")
        if any(flags.values()):
            edges.append(dict(i=i, j=j, **flags))
        for k, v in flags.items():
            hits[k] += int(v > 0)
            for x in (i, j):
                by_id[x][k] += int(v > 0)
    check(not expected, "missing pairs")
    return edges, by_id, hits


def build(mq, ranking, overlaps):
    a, b = index(mq), index(ranking)
    check(a.keys() == b.keys(), "inventory mismatch")
    claims, inventory, groups = {}, {}, defaultdict(list)
    for key, r in a.items():
        s = b[key]
        i = int(r["ID"])
        check(i not in inventory, "duplicate ID")
        for u, v in [("Stand Wien", "Stand"), ("Abschlüsse", "Abschlüsse"),
                     ("Offene Positionen", "Offen")]:
            check(r[u] == s[v], "conflicting " + v)
        stress = s["Stress_2x"]
        check(r["2× Kosten ausgewiesen"] == ("ja" if stress else "offen"), "stress mismatch")
        start = stamp(s["Start"]) if s["Start"] else ""
        end = stamp(s["Stand"])
        check(start <= end, "reversed dates")
        n = int(r["Intervalle > 0"])
        related = {int(x) for x in r["Gleiche Intervalle (IDs)"].split(",") if x.strip()}
        check(i not in related and n >= 0 and (n or not related), "invalid reference")
        if n:
            claims[i] = related
        status = r["Befund"]
        basic = status == "Zeitverlauf geprüft" and bool(stress)
        row = dict(id=i, group=key[0], account=key[1], start=start, end=end,
                   intervals=n, status=status, stress2=int(bool(stress)), basic=int(basic),
                   comparison_rank="", same_side="", opposite_side="", identical="")
        inventory[i] = row
        if (basic and not related and start and s["Offen"] == "0" and
                n == int(s["Abschlüsse"]) > 0 and all(s[k] for k in
                ("Währung", "Kapital", "Handelskosten", "Funding_erhalten", "DD", "DD_Einheit"))):
            cohort = (key[0], start, end, s["Währung"], s["Kapital"], s["DD_Einheit"])
            score = Decimal(stress.replace(",", "."))
            check(score.is_finite(), "nonfinite")
            groups[cohort].append((i, score))
    check(all(ids <= claims.keys() for ids in claims.values()), "unknown ID")
    edges, totals, hits = pairs(overlaps, claims)
    for i, t in totals.items():
        inventory[i].update(same_side=t["same_asset_side_ms"],
                            opposite_side=t["opposite_asset_side_ms"], identical=t["identical"])
    for entries in groups.values():
        if len(entries) >= 2:
            for i, score in entries:
                inventory[i]["comparison_rank"] = 1 + sum(v > score for _, v in entries)
    out = [inventory[i] for i in sorted(inventory)]
    summary = dict(rows=len(out), newest=max(r["end"] for r in out), usable=len(claims),
                   intervals=sum(r["intervals"] for r in out), pairs=len(overlaps),
                   pairs_with_hits=hits, identical_ids=sum(map(bool, claims.values())),
                   status=Counter(r["status"] for r in out),
                   stressed=sum(r["stress2"] for r in out), basic=sum(r["basic"] for r in out),
                   ranked=sum(bool(r["comparison_rank"]) for r in out))
    return out, edges, summary


def main(mq, ranking, overlap):
    guard()
    datasets, hashes = [], []
    for file, sep in [(mq, ";"), (ranking, ";"), (overlap, ",")]:
        guard()
        raw = Path(file).read_bytes().replace(b"\r\n", b"\n").rstrip(b"\n") + b"\n"
        hashes.append(hashlib.sha256(raw).hexdigest())
        if sep == ",":
            # MQ07 contains no timestamp. Pin the verified pre-2027 extract.
            check(hashes[-1] == "d9480714e51da845e81066c33c84f91f40dab45a9335f181c257c26dccf79d5f",
                  "unverified MQ07 snapshot")
        datasets.append(list(csv.DictReader(raw.decode("utf-8-sig").splitlines(), delimiter=sep)))
    out, edges, summary = build(*datasets)
    guard()
    for name, rows in [("quality.csv", out), ("overlap.csv", edges)]:
        with open(name, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    summary["input_sha256"] = hashes
    Path("summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
