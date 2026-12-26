"""M19.106–107: scheduled exit sensitivity on the frozen M19.98 cohort."""
import csv
import json
import math
from pathlib import Path
import sys
import history
from history import M, guard


def schedule(t, hold, signals, volume):
    if type(t) is not int or type(hold) is not int or hold not in (240, 300, 360, 420, 480):
        raise ValueError('horizon')
    if t not in signals or len(signals) != len(set(signals)):
        raise ValueError('keys')
    for ts in signals:
        if type(ts) is not int or ts < 0 or ts % (15*M):
            raise ValueError('grid')
        guard(ts)
    due = t + hold*M
    guard(due + 6*M)
    if len(volume) != 7 or any(type(v) not in (float,int) or not math.isfinite(v) or v < 0 for v in volume):
        raise ValueError('volume')
    concurrent = due in signals
    start = 5 if concurrent else 1
    return concurrent, next((i for i in range(start, 7) if volume[i] > 0), None)


def run(folder, ratesfile, paths):
    ref = json.loads(Path(__file__).with_name('baseline.json').read_text())
    if history.run(folder, ratesfile, paths) != ref:
        raise ValueError('archive mismatch')
    rates = {int(t): v for t,v in json.loads(ratesfile.read_bytes())['rates'].items()}
    guard(max(rates))
    rows = list(csv.DictReader((folder/'signals.csv').read_text(encoding='utf-8-sig').splitlines()))
    signals = [int(r['signal']) for r in rows]
    output = {}
    for name,key in history.RULES.items():
        free, cash = 0, 1000.
        fills = []
        for t, row in zip(signals, rows):
            if t + 5*M < free:
                continue
            guard(t + 720*M)
            bars = json.loads((paths/f'{t}.json').read_bytes())
            h = 240 if name == 'Control' else int(row[key])
            volume = [b['volume'] for b in bars[h:h+7]]
            overlap, lag = schedule(t, h, signals, volume)
            j = history.at(bars, h)
            size = min(cash, 1000.)
            def pnl(k):
                return history.value(t, bars, rates, 5, k, size, 7)
            base = pnl(j)
            minute1 = pnl(history.at(bars, h+1))
            fills.append(dict(signal=t, overlap=overlap, lag=lag, baseline=base,
                              minute1=minute1, planned=None if lag is None else pnl(h+lag)))
            cash += base
            free = t + j*M
        expected = ref['accounts'][name]
        one = math.fsum(f['minute1']-f['baseline'] for f in fills)
        if (len(fills) != expected['per_side_bp']['7']['trades']
            or abs(cash-1000-expected['per_side_bp']['7']['net_usdt']) > 1e-6
            or abs(one-expected['fixed_cohort']['exit_plus_1m']['delta_usdt']) > 1e-6):
            raise ValueError('cohort mismatch')
        complete = all(f['lag'] is not None for f in fills)
        output[name] = dict(
            trades=len(fills), overlap=sum(f['overlap'] for f in fills),
            empty_at_target=sum(f['lag'] != (5 if f['overlap'] else 1) for f in fills),
            missing=sum(f['lag'] is None for f in fills),
            blocked_next_entry=sum(f['overlap'] and f['lag'] is not None and f['lag'] > 5 for f in fills),
            minute1_delta=round(one,6),
            scheduled_delta=round(math.fsum(f['planned']-f['baseline'] for f in fills),6) if complete else None,
            overlap_effect=round(math.fsum(f['planned']-f['minute1'] for f in fills),6) if complete else None,
            conflicts=[dict(signal=f['signal'], lag=f['lag'],
                            vs_minute1=round(f['planned']-f['minute1'],6) if f['lag'] is not None else None)
                       for f in fills if f['overlap']])
    return output


if __name__ == '__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:])), indent=2, allow_nan=False))
