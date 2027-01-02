from datetime import date, datetime, UTC, timedelta
from itertools import groupby, pairwise
from hashlib import sha256
from pathlib import Path
import csv
import json

DAY = timedelta(days=1)


def window(p):
    if len(p) != 8 or None in p:
        raise ValueError('incomplete')
    edges = sum(a != b for a, b in pairwise(p))
    visible = int(p[0] != p[-1])
    hidden = p.count('stress') if 'stress' not in (p[0], p[-1]) else 0
    return edges, visible, int(edges > 0 and not visible), hidden


def audit():
    for line in Path('inputs.sha256').read_text().splitlines():
        digest, name = line.split()
        if sha256(Path(name).read_bytes()).hexdigest() != digest:
            raise ValueError(name)
    from inputs import cycle, reference
    with open('inputs/daily.csv') as f:
        rows = [tuple(map(int, row)) for row in list(csv.reader(f))[1:]]
    labels, control = {}, {}
    for i in range(228, len(rows)+1):
        block = rows[i-228:i]
        t = block[-1][0] + 86400
        d = datetime.fromtimestamp(t, UTC).date()
        obs = cycle.decide(cycle.Snapshot(block, t, verified=True), t)
        key = date(2024, 6, 16) + (i-228)*DAY
        ref = reference.classify([row[1] for row in block])
        if d != key or (obs.base, obs.phase) != ref or d in labels:
            raise ValueError(d)
        labels[d] = obs.phase
        control[key] = ref
    if len(labels) != 899 or sum(x != y for x, y in pairwise(labels.values())) != 176:
        raise ValueError('baseline')
    weeks = {}
    with open('inputs/weeks.csv') as f:
        for record in csv.DictReader(f):
            d = date.fromisoformat(record['week'])
            if d.weekday() or d in weeks or control[d][0] != record['phase']:
                raise ValueError(d)
            p = [labels[d+j*DAY] for j in range(8)]
            a = window(p)
            # Independent date filter, run count and stress-day set.
            end = d + 7*DAY
            span = [s for k, (_, s) in control.items() if d <= k <= end]
            runs = [s for s, _ in groupby(span)]
            interior = [k.isoformat() for k, (_, s) in control.items()
                        if d < k < end and s == 'stress']
            if runs[0] == 'stress' or runs[-1] == 'stress':
                interior = []
            if a != (len(runs)-1, int(runs[0] != runs[-1]),
                     int(len(runs)>1 and runs[0] == runs[-1]), len(interior)):
                raise ValueError('crosscheck')
            weeks[d] = a, interior
    if len(weeks) != 63:
        raise ValueError('sample')
    daily, edge, back, days = map(sum, zip(*(v[0] for v in weeks.values())))
    return dict(weeks=len(weeks), transitions=daily, endpoint_changes=edge,
                excess=daily-edge, return_weeks=back, hidden_stress_days=days,
                hidden_stress={str(k): v[1] for k, v in weeks.items() if v[1]})


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
