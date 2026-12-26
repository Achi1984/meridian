"""Private offline diagnostics. stdout only. Do not commit inputs or outputs."""
import argparse
import csv
import json
import math
from datetime import datetime, timezone
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

spec = spec_from_file_location('strict_pairs', Path(__file__).resolve().parents[1]/'m13/validation/paper.py')
pairs = module_from_spec(spec)
spec.loader.exec_module(pairs)


def compare(model, paper):
    model, paper = list(model), list(paper)
    left, right = pairs.index(model), pairs.index(paper)
    report = pairs.compare(model, paper)
    # Keep the entire normalized identity even if signal ids recur across windows.
    def identity(key):
        return dict(zip(pairs.FIELDS, [*key[:5], key[5].isoformat(), key[6].isoformat()]))

    for delta, key in zip(report['deltas'], sorted(left.keys() & right.keys()), strict=True):
        delta['identity'] = identity(key)
    report['missing_from_paper'] = [identity(k) for k in sorted(left.keys()-right.keys())]
    report['missing_from_model'] = [identity(k) for k in sorted(right.keys()-left.keys())]
    return report


def timestamp(ms):
    if type(ms) not in (int, float) or not math.isfinite(ms) or ms <= 0:
        raise ValueError('invalid timestamp')
    dt = datetime.fromtimestamp(ms/1000, timezone.utc)
    if dt.year >= 2027:
        raise ValueError('reserved')
    return dt


def balances(report):
    asof = timestamp(report['as_of_ms'])
    seen = set()
    result = []
    for group in ('accounts', 'legacy'):
        for row in report[group]:
            account = row['branch']
            if not account or account in seen:
                raise ValueError('duplicate or empty account')
            seen.add(account)
            issues = []
            if row.get('observed_ms') is None:
                issues.append('missing_time')
            else:
                age = (asof-timestamp(row['observed_ms'])).total_seconds()
                if age < 0:
                    issues.append('future_snapshot')
                elif age > 86400:
                    issues.append('stale')
            values = [row.get(k+'_usdt') for k in ('initial', 'equity', 'total_net')]
            if any(type(x) not in (int, float) or not math.isfinite(x)
                   for x in values if x is not None):
                raise ValueError('invalid amount')
            start, equity, net = values
            if 'funding_gaps' in row['warnings']:
                issues.append('funding_gaps' if net is None else 'ambiguous_net')
            if None in values:
                issues.append('incomplete')
            elif abs(equity-start-net) > 1e-5:
                issues.append('balance_mismatch')
            result.append(dict(group=group, account=account, issues=issues))
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source')
    cli.add_argument('paper', nargs='?')
    args = cli.parse_args()
    with open(args.source) as source:
        if args.paper:
            with open(args.paper) as paper:
                output = compare(csv.DictReader(source), csv.DictReader(paper))
        else:
            output = balances(json.load(source))
    print(json.dumps(output, allow_nan=False))
