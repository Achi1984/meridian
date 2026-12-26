"""M17.07: deterministic proposal generation, never a release mechanism."""
import csv
import hashlib
import json
from pathlib import Path
from statistics import fmean

from hunter import MARKETS, PRICES, PINS, RULES, load, scan, stamp


def summarize(case):
    rows = case['trades']
    n = len(rows)
    net = [r['net'] for r in rows]
    annual = [sum(r['net'] for r in rows if r['entry'].startswith(str(y))) for y in range(2020,2024)]
    positive = sum(x > 0 for x in annual)
    ex5 = sum(sorted(net)[:-5])
    mean = fmean(net) if n else None
    stress = fmean(r['stress'] for r in rows) if n else None
    checks = dict(sample=n >= 30, net=bool(n and mean > 0), stress=bool(n and stress > 0),
                  ex5=ex5 > 0, baseline=bool(n and mean > case['baseline']), years=positive >= 3)
    failed = [k for k, ok in checks.items() if not ok]
    return dict(n=n, blocked=case['blocked'], mean_net=mean, mean_stress=stress,
                baseline=case['baseline'], hold_net=fmean(r['hold_net'] for r in rows) if n else None,
                gross=fmean(r['gross'] for r in rows) if n else None,
                mean_cost=fmean(r['cost'] for r in rows) if n else None,
                ex5_sum=ex5, positive_years=positive,
                posthoc_stress_ex5_sum=sum(sorted(r['stress'] for r in rows)[:-5]),
                **{f'net_sum_{y}': v for y,v in enumerate(annual, 2020)},
                zero_context=sum(r['zero_context'] for r in rows),
                zero_execution=sum(r['zero_execution'] for r in rows),
                verdict='reject' if failed else 'research_only', failed='|'.join(failed))


def definition(symbol, partner, rule):
    key = f'm17.07-v1-{symbol}-{rule}'
    spec = dict(version=key, market=symbol, partner=partner, rule=rule,
                    condition=RULES[rule][0], reason=RULES[rule][1],
                    entry='Long am Open 4h nach Signal', exit='24h nach Einstieg',
                    stop='Erstes 4h-Open mindestens 3% unter Einstieg, Ausführung zum Open',
                    regime='unfiltered', source=PRICES, sha256=PINS[PRICES],
                    sample='2020-01-01/2024-01-01 UTC end exclusive', side_bp=10)
    spec['id'] = hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()
    return spec


def build():
    data = load()
    trials, ledger = [], []
    for case in scan(data):
        symbol, rule = case['symbol'], case['rule']
        spec = definition(symbol, case['partner'], rule)
        key = spec['version']
        trials.append(dict(**spec, **summarize(case)))
        ledger.extend(dict(version=key, **t) for t in case['trades'])
    if len({x['id'] for x in trials}) != len(MARKETS)*len(RULES):
        raise ValueError('trial count')
    candidates = sorted((t for t in trials if t['verdict']=='research_only'),
                        key=lambda r: (-r['mean_stress'],r['id']))
    return trials, candidates, ledger, {s:[stamp(b['openTime']).isoformat() for b in bars
                                          if not b['quoteVolume']] for s,bars in data.items()}


def export(dest):
    trials, candidates, ledger, gaps = build()
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=False)
    for name, rows in [('trials',trials), ('ledger',ledger)]:
        with (dest/(name+'.csv')).open('w',encoding='utf-8',newline='') as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    with (dest/'proposals.json').open('w',encoding='utf-8') as f:
        json.dump(dict(proposals=candidates, zero_volume=gaps, winners=[]), f,
                  indent=2, ensure_ascii=False, allow_nan=False)
        f.write('\n')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('new_output_directory')
    export(parser.parse_args().new_output_directory)
