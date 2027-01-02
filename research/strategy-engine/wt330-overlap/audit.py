"""WT330 time dependence only. Python 3.10+, standard library."""
import csv
import hashlib
import io
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from itertools import combinations
from pathlib import Path

SHA = "c383f2330d5d6ab8e034518d3366a045a08cc58806b88bf46d9f64c35e9536e4"
BASE = datetime(2026, 5, 1, tzinfo=timezone.utc)
MARKETS = ("AVAX", "LINK", "SOL")


def parse(raw):
    seen = set()
    known, envelope = [], []
    for r in csv.DictReader(io.StringIO(raw.decode("utf8"))):
        market, k, end = r["market"], int(r["k"]), int(r["last"])
        if (market not in MARKETS or (market, k) in seen or
                r["optional"] not in ("0", "1") or r["signal"] not in ("0", "1") or
                not 96 <= k < 22 * 96 or not k + 2 <= end < 31 * 96 or
                r["utc"] != (BASE + timedelta(minutes=15*k)).isoformat()):
            raise ValueError((market, k))
        seen.add((market, k))
        if r["signal"] == "1":
            window = (k + 2, end, market)
            envelope.append(window)
            if r["optional"] == "0":
                known.append(window)
    return known, envelope


def sweep(rows):
    active, pairs, blocks = set(), set(), []
    for i, (start, end, _) in enumerate(rows):
        active = {j for j in active if rows[j][1] >= start}
        pairs.update((j, i) for j in active)
        if not active:
            blocks.append([])
        blocks[-1].append(i)
        active.add(i)
    finish, count = -1, 0
    for start, end, _ in sorted(rows, key=lambda x: x[1]):
        if start > finish:
            count += 1
            finish = end
    return pairs, {frozenset(b) for b in blocks}, count


def reference(rows):
    # Enumerate each occupied bar, then traverse the overlap graph.
    bars, edges = defaultdict(list), defaultdict(set)
    for i, (start, end, _) in enumerate(rows):
        for t in range(start, end + 1):
            bars[t].append(i)
    pairs = {p for ids in bars.values() for p in combinations(ids, 2)}
    for i, j in pairs:
        edges[i].add(j)
        edges[j].add(i)
    remaining, groups = set(range(len(rows))), set()
    while remaining:
        todo, group = [remaining.pop()], set()
        while todo:
            i = todo.pop()
            group.add(i)
            todo.extend(edges[i] & remaining)
            remaining.difference_update(edges[i])
        groups.add(frozenset(group))
    # Longest compatible sequence by start order, using only graph edges.
    best = []
    for i in range(len(rows)):
        best.append(1 + max((best[j] for j in range(i) if j not in edges[i]), default=0))
    return pairs, groups, max(best, default=0)


def audit(windows):
    rows = sorted(windows)
    result = sweep(rows)
    if result != reference(rows):
        raise ValueError("reference mismatch")
    pairs, groups, disjoint = result
    cross = Counter()
    for i, j in pairs:
        a, b = rows[i], rows[j]
        if a[2] != b[2]:
            cross[tuple(sorted((a[2], b[2]))), a[0] == b[0]] += 1
    starts = Counter(a for a, _, _ in rows)
    return dict(signals=len(rows), markets=dict(Counter(m for _, _, m in rows)),
                starts=len(starts), shared_starts=sum(n > 1 for n in starts.values()),
                blocks=len(groups), largest_block=max(map(len, groups), default=0),
                max_disjoint=disjoint, within_market=len(pairs)-sum(cross.values()),
                cross_market={"-".join(p): dict(equal=cross[p, True], offset=cross[p, False])
                              for p in combinations(MARKETS, 2)},
                cross_offset=sum(n for (_, same), n in cross.items() if not same))


def run(raw):
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError("input digest")
    known, envelope = parse(raw)
    return dict(known=audit(known), envelope=audit(envelope), sha256=SHA)


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1]).read_bytes()), indent=2, sort_keys=True))
