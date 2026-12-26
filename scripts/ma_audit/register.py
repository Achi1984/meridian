"""Frozen historical evidence index. Never count rows as independent trials."""
import csv
import hashlib
import io
import json
import math
import sys
from collections import Counter
from pathlib import Path
from statistics import NormalDist, mean, stdev

HERE = Path(__file__).resolve().parent
BASE = 'a4514795556c46d5a099ffcf7d42b8da20b4a4df'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def holm(p):
    require(p and all(math.isfinite(x) and 0 <= x <= 1 for x in p), 'invalid p')
    out = [0.] * len(p)
    floor = 0.
    for rank, i in enumerate(sorted(range(len(p)), key=p.__getitem__)):
        floor = max(floor, min(1., (len(p)-rank)*p[i]))
        out[i] = floor
    return out


def dsr(returns, *, independent_trials, sharpe_sd):
    """Bailey & Lopez de Prado (2014), zero null, common nonannualized frequency."""
    n = independent_trials
    require(isinstance(n, int) and 2 <= n <= 10**12 and
            math.isfinite(sharpe_sd) and sharpe_sd > 0, 'missing trial evidence')
    require(len(returns) >= 4 and all(map(math.isfinite, returns)), 'returns')
    mu, sigma = mean(returns), stdev(returns)
    require(sigma > 0, 'flat returns')
    sr = mu/sigma
    z = [(r-mu)/sigma * math.sqrt(len(returns)/(len(returns)-1)) for r in returns]
    skew = mean(x**3 for x in z)
    kurt = mean(x**4 for x in z)
    normal, gamma = NormalDist(), 0.5772156649015329
    benchmark = -sharpe_sd * ((1-gamma)*normal.inv_cdf(1/n)
                              + gamma*normal.inv_cdf(1/(math.e*n)))
    variance = 1-skew*sr+(kurt-1)*sr**2/4
    require(variance > 0 and math.isfinite(variance), 'undefined variance')
    return normal.cdf((sr-benchmark)*math.sqrt((len(z)-1)/variance))


def sources():
    paths = {}
    for line in (HERE/'sources.sha256').read_text().splitlines():
        digest, name = line.split()
        require(name not in paths and name.startswith(('m13/', 'm14', 'm15', 'm16'))
                and '..' not in name and name.endswith('.csv') and '2027' not in name,
                'source scope')
        paths[name] = digest
    require(len(paths) == 61, 'incomplete manifest')
    return paths


def table(name, digest):
    raw = (HERE.parent/name).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == digest, name)
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
    require(len(set(reader.fieldnames)) == len(reader.fieldnames), 'duplicate column')
    rows = list(reader)
    require(rows and all(None not in r and None not in r.values() for r in rows), name)
    return rows


def verify_family(rows, repeats):
    require((len(rows), len(repeats)) == (85, 27), 'family incomplete')
    ids = {r['id'] for r in rows}
    require(len(ids) == 85 and all(r['original'] in ids for r in repeats), 'identity')
    adjusted = holm([float(r['p']) for r in rows])
    hits = []
    for row, value in zip(rows, adjusted):
        # Published p values have nine decimals. Propagate rounding through Holm.
        require(abs(value-float(row['holm'])) <= 86*5.01e-10, row['id'])
        selected = value < .05 and float(row['t']) > float(row['threshold'])
        require(str(selected) == row['candidate'], 'candidate mismatch')
        if selected:
            hits.append(row['id'])
    return hits


def build():
    tables = {name: table(name, digest) for name, digest in sources().items()}
    hits = verify_family(tables['m13/registry/registry.csv'], tables['m13/registry/repeats.csv'])
    evidence = []
    seen = {}
    for name, rows in tables.items():
        for number, row in enumerate(rows, 1):
            payload = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
            fingerprint = hashlib.sha256(payload.encode()).hexdigest()
            evidence.append(dict(series=name[:3], source=name, record=number,
                                 exact_copy_of=seen.get(fingerprint, ''), row=payload))
            seen.setdefault(fingerprint, f'{name}#{number}')
    summary = dict(base=BASE, sources=len(tables), records=dict(Counter(r['series'] for r in evidence)),
                   exact_copies=len(evidence)-len(seen), m13_holm_hits=hits,
                   global_dsr=None, global_holm=None)
    return evidence, summary


if __name__ == '__main__':
    records, report = build()
    print(json.dumps(report, indent=2), file=sys.stderr)
    writer = csv.DictWriter(sys.stdout, fieldnames=records[0], lineterminator='\n')
    writer.writeheader()
    writer.writerows(records)
