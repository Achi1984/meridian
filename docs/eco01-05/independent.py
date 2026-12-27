"""ECO01–03: second calculation from pinned journals, using decimal cash flows.

Local read-only audit of a single paper snapshot. Discrepancies raise errors.
Reported funding is reconciled, not reconstructed from independent market data.
Run: python3 -B independent.py PATH_TO_LOCAL_INPUT
"""
from decimal import Decimal as D
from hashlib import sha256
from pathlib import Path
from statistics import median
import json
import sys

MANIFEST = 'ff65c40a169ba028a589d703837f12e61cfdd9adcd80511be2f186ae9a060d74'
WLD = 'ae9f62e5448d3a51b3284f0caafb8680131c052eaae8bcfd61b241240dab1a0e'
REPORT = '702b5ae17fbd8fe62f516db168b975fbf9876ec5e2c71ac76d013edf1fe62516'


def pinned(path, digest, journal=False):
    data = path.read_bytes()
    if journal:  # Existing events.tsv convention
        data = data.rstrip()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f'wrong snapshot: {path.name}')
    return data


def close(actual, expected):
    if abs(actual-expected) > D('0.00000001'):
        raise ValueError('cash flow or quantity mismatch')


def algo(root):
    accounts = json.loads(pinned(root / 'report.json', REPORT), parse_float=D)['accounts']
    branches = {}
    manifest = pinned(Path(__file__).with_name('events.tsv'), MANIFEST)
    for line in manifest.decode().splitlines():
        name, _, file, digest = line.split()
        records = json.loads(pinned(root/name/'events'/file, digest, True), parse_float=D)
        for t in records:
            if t['action'] != 'comparison':
                pair = branches.setdefault(name, {}).setdefault(t['at'], {})
                if t['action'] in pair or t['action'] not in ('entry','exit'):
                    raise ValueError('duplicate or invalid event')
                pair[t['action']] = t
    prices, results, all_times = {}, {}, []
    for name, book in branches.items():
        ref, = (r for r in accounts if r['branch'] == name)
        if ref['open'] or ref['closed'] != len(book):
            raise ValueError(name)
        hold = int(name.split('-')[-1].replace('paper','60'))
        equity = D(ref['initial_usdt'])
        start = equity
        prev = ref['start_ms']
        fees = paid = gross = D(0)
        for at, pair in sorted(book.items()):
            buy, sell = pair['entry'], pair['exit']
            if not (prev <= at < sell['exit_time'] <= ref['observed_ms']
                    and sell['exit_time']-at == hold*60000):
                raise ValueError('holding period')
            prev = sell['exit_time']
            close(prices.setdefault(at,buy['entry']),buy['entry'])
            for field in ('entry','qty','entry_fee'):
                close(buy[field],sell[field])
            opening = buy['qty']*buy['entry']
            proceeds = buy['qty']*sell['price']
            close(opening,min(start,equity))
            for amount, field in [(opening,'entry_fee'),(proceeds,'exit_fee')]:
                close(amount*D('.0007'),sell[field])
            flow = proceeds*D('.9993')-opening*D('1.0007')-sell['funding']
            close(flow,sell['net'])
            close(proceeds-opening,sell['gross'])
            equity += flow
            fees += (opening+proceeds)*D('.0007')
            gross += proceeds-opening
            paid += sell['funding']
        close(equity,ref['equity_usdt'])
        close(equity-start,ref['total_net_usdt'])
        all_times.append(set(book))
        results[name] = dict(count=len(book),gross=gross,fees=fees,funding_paid=paid,net=equity-start)
    return dict(books=results,unique_times=len(prices),common_times=len(set.intersection(*all_times)))


def wld(root):
    doc=json.loads(pinned(root/'wld.json',WLD),parse_float=D)
    ref=doc['accounts']['baseline']
    if doc['orders_placed'] or ref['position'] is not None:
        raise ValueError('unexpected order or position')
    fees = paid = gross = impact = net = D(0)
    lag, same_bar, prev = [], 0, doc['start_ms']
    for leg in ref['ledger']:
        start, end = leg['entry_ms'], leg['exit_bar_ms']
        if not (prev <= start <= end <= doc['observed_ms']
                and leg['signal_observed_ms'] <= leg['entry_receipt_ms'] <= leg['exit_receipt_ms']):
            raise ValueError('WLD chronology')
        prev = end
        lag.append(D(leg['signal_observed_ms']-start)/60000)
        same_bar += (start==end)
        side = leg['side']
        x,y = leg['entry_fill'],leg['exit_fill']
        q = D(100)/x
        # Reverse the adverse price adjustment to recover the pre-impact spread.
        k = side*D('.0005')
        ideal = q*side*(y/(1-k)-x/(1+k))
        after = q*side*(y-x)
        fee = q*(x+y)*D('.0008')
        cash = after-fee-leg['funding_paid']
        for field,value in [('gross',ideal),('slippage',ideal-after),('fees',fee),('net',cash)]:
            close(value,leg[field])
        gross += ideal
        impact += ideal-after
        paid += leg['funding_paid']
        net += cash
        fees += fee
    for field,value in [('trades',len(lag)),('fees',fees),('funding_paid',paid),('slippage',impact),
                        ('total_net',net),('equity',D(1000)+net)]:
        close(value,ref[field])
    return dict(count=len(lag),gross=gross,fees=fees,slippage=impact,funding_paid=paid,net=net,
                late=sum(x>0 for x in lag),same_bar=same_bar,median_minutes=median(lag),
                min_minutes=min(lag),max_minutes=max(lag))


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    print(json.dumps(dict(ALGO=algo(folder), WLD=wld(folder),state='LOCKED'),
                     indent=2,default=lambda v: float(round(v,9))))
