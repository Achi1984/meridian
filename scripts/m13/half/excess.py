"""M13.42. Reprice the fixed base ledger without importing simulation code."""
import csv
import gzip
import json
import math
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEVEN = HERE.parent / 'seven'
EPS = 1e-8


def reprice(r, bars, final_open, rates):
    start = bars[0][0]
    amount = float(r['amount'])
    stop = 1.10 * start
    minute = next((i+1 for i, b in enumerate(bars) if b[1] >= stop*(1-1e-13)), None)
    if minute is None:
        reason, minute, exit_px = 'time', len(bars), final_open
    else:
        following = bars[minute][0] if minute < len(bars) else final_open
        reason, exit_px = 'stop', max(stop, bars[minute-1][0], following)
    if (r['reason'], int(r['minutes']), int(r['side'])) != (reason, minute, -1):
        raise ValueError('exit mismatch')
    prev = 0
    transfers = []
    for h, interval, rate, mark in rates:
        if not 0 < h <= 120:
            continue
        if h-prev != interval or interval not in (1, 2, 4, 8) or not mark or mark <= 0:
            raise ValueError('funding gap')
        if h*60 <= minute:
            transfers.append(amount * rate * mark/start)
        prev = h
    if prev != 120:
        raise ValueError('funding incomplete')
    received = math.fsum(transfers)
    planned = amount * .1021
    fees = amount * .001 * (1+exit_px/start)
    loss = amount*(exit_px/start-1)+fees-received
    slip = amount * (exit_px-stop)/start
    excess = loss-planned
    residual = excess-(slip*1.001-received)
    for k, expected in dict(planned=planned, fees=fees, funding=received, net=-loss).items():
        if not math.isclose(float(r[k]), expected, abs_tol=EPS, rel_tol=0):
            raise ValueError((k, r[k], expected))
    if abs(residual)>EPS or (excess>EPS) != (-float(r['net'])-float(r['planned'])>EPS):
        raise ValueError('attribution mismatch')
    if excess <= EPS:
        return None
    if reason != 'stop':
        raise ValueError('unexpected non-stop excess')
    cause = ('both' if slip>EPS else 'funding') if received < -EPS else 'stop'
    return dict(day=r['day'], coin=r['coin'], minute=minute, planned=planned, loss=loss,
                excess=excess, stop_price_cost=slip, extra_fee=slip*.001, funding_cost=-received,
                residual=residual, cause=cause)


def main():
    parts = sorted(SEVEN.glob('fills.part*'))
    rows = csv.DictReader(b''.join(p.read_bytes() for p in parts).decode().splitlines())
    base = [r for r in rows if r['mode']=='base' and r['bp']=='10']
    selected = {(r['coin'],r['day']):r for r in base}
    if len(base)!=138 or len(selected)!=138:
        raise ValueError('baseline changed')
    dates = {}
    for c, d in selected:
        start = date.fromisoformat(d)
        end = start+timedelta(days=5)
        if start<date(2021,12,1) or end>=date(2026,12,1):
            raise ValueError('outside window')
        dates[c,d] = c,str(end)
    wanted = set(selected) | set(dates.values())
    daily, rates = {}, {}
    for i in range(8):
        with (HERE.parent/f'days{i}.csv').open() as f:
            for c,d,px,*_ in csv.reader(f):
                if (c,d) in wanted:
                    daily[c,d]=float(px)
        with (HERE.parent/f'extra{i}.jsonl').open() as f:
            for c,d,*_,events in map(json.loads,f):
                if (c,d) in selected:
                    rates[c,d]=events
    output=[]
    for i in range(8):
        with gzip.open(SEVEN/f'raw{i}.gz','rt') as f:
            for c,d,bars,_,_,err in map(json.loads,f):
                key=c,d
                if key not in selected:
                    continue
                if err or len(bars)!=7200 or bars[0][0]!=daily[key]:
                    raise ValueError(key)
                row=reprice(selected.pop(key),bars,daily[dates[key]],rates[key])
                if row:
                    output.append(row)
    if selected or len(output)!=36:
        raise ValueError('missing data or unexpected count')
    output.sort(key=lambda r:-r['excess'])
    with (HERE/'excess.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=output[0],lineterminator='\n')
        writer.writeheader()
        for row in output:
            writer.writerow({k:f'{v:.10f}' if isinstance(v,float) else v for k,v in row.items()})


if __name__=='__main__':
    main()
