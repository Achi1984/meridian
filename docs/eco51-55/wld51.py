"""ECO51. Audit two existing closed-bar entries. A trade print is not a fill."""
from datetime import datetime, timezone, timedelta
from decimal import Decimal as D
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
STEP = 1800000
DAY = 86400000
TZ = timezone(timedelta(hours=8))


def require(flag):
    if not flag:
        raise ValueError('inconsistent WLD input')


def pinned(p, digest):
    data = p.read_bytes()
    require(sha256(data).hexdigest() == digest)
    return data


def ticks(start, end, pins):
    days = {datetime.fromtimestamp(t/1000, TZ).date()
            for t in [*range(start, end, DAY), end-1]}
    last = None
    for day in sorted(days):
        name = f'WLD-USDT-SWAP-trades-{day}.zip'
        p = ROOT/'tape40'/name
        pinned(p,pins[name])
        with ZipFile(p) as z:
            file, = z.namelist()
            with z.open(file) as s:
                require(next(s).strip() == b'instrument_name,trade_id,side,price,size,created_time,source')
                for line in s:
                    market, seq, _, px, size, stamp, _ = line.split(b',')
                    t = int(stamp)
                    if start <= t < end:
                        i = int(seq)
                        require(market == b'WLD-USDT-SWAP' and D(size.decode()) > 0)
                        require(last is None or (t >= last[0] and i == last[1]+1))
                        last = (t,i)
                        yield t,i,D(px.decode())


def classify(opening, observed, hit, receipt):
    require(opening < observed < hit < receipt)
    return dict(observed_after_open_ms=observed-opening,
                observed_to_stop_ms=hit-observed,stop_before_receipt_ms=receipt-hit,
                causal_open=False, paper_booked_by_hit=False, confirmed_fill=None)


def audit(n,ledger,pins):
    row = ledger[n-1]
    prior = ledger[n-2]
    side, start = row['side'], row['entry_ms']
    observed, receipt = row['signal_observed_ms'], row['entry_receipt_ms']
    require(side in (-1,1) and start == row['signal_ms'] and row['reason']=='stop')
    require(prior['exit_receipt_ms'] <= observed and prior['exit_bar_ms'] < start)
    require(start+STEP <= receipt <= row['exit_receipt_ms'])
    values = list(ticks(start-49*STEP,row['exit_bar_ms']+STEP,pins))
    channel = [(t,p) for t,_,p in values if t < start-STEP]
    require(len({t//STEP for t,p in channel}) == 48)
    low, high = min(p for t,p in channel),max(p for t,p in channel)
    close = [p for t,_,p in values if start-STEP <= t < start][-1]
    require(int(close > high)-int(close < low) == side)
    current = [v for v in values if v[0] >= start]
    opening, _, px = current[0]
    fill = px*(1+side*D('.0005'))
    require(abs(fill-row['entry_fill']) < D('1e-14'))
    stop = fill*(1-side*D('.02'))
    target = fill*(1+side*D('.06'))
    hit, trade_id, print_px = next(v for v in current if side*(v[2]-stop)<=0)
    require(hit//STEP*STEP == row['exit_bar_ms'])
    require(all(side*(p-target)<0 for t,_,p in current if t<=hit))
    interim = [(t,p) for t,_,p in current if observed < t < hit]
    require(interim and opening < observed)
    return dict(n=n,side=side,channel_low=low,channel_high=high,close=close,
                entry_bar=start,open_print=opening,open_price=px,paper_entry=fill,
                signal_observed=observed,first_later_print=interim[0],print_count=len(interim),
                previous_exit_observed=prior['exit_receipt_ms'],
                threshold=stop,stop_time=hit,stop_id=trade_id,stop_print=print_px,
                entry_receipt=receipt,exit_receipt=row['exit_receipt_ms'],
                **classify(opening,observed,hit,receipt))


def run():
    journal=json.loads(pinned(ROOT/'input/wld.json','ae9f62e5448d3a51b3284f0caafb8680131c052eaae8bcfd61b241240dab1a0e'),parse_float=D)
    require(journal['orders_placed'] is False and journal['instrument']=='WLD-USDT-SWAP')
    pinned(ROOT/'proof/wld.txt','f7d4c1d2c6b4a929cd0c6e676ca93b7239558a055d021c931453f43ae234fe3d')
    raw=pinned(ROOT/'tape40.sha256','ed8f7a0432ea1e03b5633eabfb92d521ea92cab9938453155321aefae8db2100')
    pins={name:pin for pin,name in map(str.split,raw.decode().splitlines())}
    return [audit(n,journal['accounts']['baseline']['ledger'],pins) for n in (6,16)]


if __name__=='__main__':
    print(json.dumps(run(),default=str,indent=2))
