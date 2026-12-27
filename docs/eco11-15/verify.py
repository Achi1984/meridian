"""ECO15: independent, offline reconstruction of the fixed paper sample.
No quotes or funding-rate history available. Funding is a signed journal debit.
All monetary outputs in USDT. A negative margin is a deficit, not a budget.
"""
import json
import sys
from datetime import datetime
from decimal import Decimal as D
from hashlib import sha256
from pathlib import Path


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"unverified snapshot {path}")
    return value


def equal(x, y):
    if abs(x-y) > D('1e-9'):
        raise ValueError((x, y))


def verify(folder):
    folder = Path(folder)
    desc = folder.parent / 'src'
    jobs = checked(desc/'times.tsv', '957532c818e82b0a893ee421470c2c3472a77ba0c03c772e7217ceb1bb5f1d43')
    manifest = checked(desc/'events.tsv', 'ff65c40a169ba028a589d703837f12e61cfdd9adcd80511be2f186ae9a060d74')
    wld = checked(folder/'wld.json', 'ae9f62e5448d3a51b3284f0caafb8680131c052eaae8bcfd61b241240dab1a0e')
    runs = {run: int(datetime.fromisoformat(dt).timestamp()*1000)
            for run, _, dt, _ in map(str.split, jobs.decode().splitlines())}
    entries, exits = {}, {}
    for book, _, name, digest in map(str.split, manifest.decode().splitlines()):
        payload = (folder/book/'events'/name).read_bytes().rstrip()
        if sha256(payload).hexdigest() != digest:
            raise ValueError(name)
        for event in json.loads(payload, parse_float=D):
            if event['action'] == 'comparison':
                continue
            key = book, event['at']
            dest = {'entry': entries, 'exit': exits}[event['action']]
            if key in dest:
                raise ValueError(key)
            dest[key] = (event, runs[name.split('-')[0]])
    if entries.keys() != exits.keys():
        raise ValueError('unpaired')
    ledger = {}

    def record(book, start, end, seen, received, size, volume, gross, fees, impact, paid, net):
        if not (start < end and start < seen and end <= received):
            raise ValueError('unexpected timing')
        calculated = gross - fees - impact - paid
        equal(calculated, net)
        ledger.setdefault(book, []).append(dict(start=start, end=end, size=size,
            volume=volume, gross=gross, fees=fees, impact=impact,
            funding_paid=paid, net=calculated, entry_delay=seen-start, exit_delay=received-end))

    for (book, start), (buy, seen) in entries.items():
        sell, received = exits[book, start]
        for field in ('entry', 'qty', 'entry_fee'):
            equal(buy[field], sell[field])
        size = buy['qty'] * buy['entry']
        proceeds = buy['qty'] * sell['price']
        equal(proceeds-size, sell['gross'])
        fee = (size + proceeds) * D('0.0007')
        equal(fee, buy['entry_fee'] + sell['exit_fee'])
        # No separately posted impact in ALGO. Actual slippage remains unknown.
        record(book, start, sell['exit_time'], seen, received, size, size+proceeds,
               proceeds-size, fee, D(0), sell['funding'], sell['net'])

    sample = json.loads(wld, parse_float=D)
    rules = sample['rules']
    for leg in sample['accounts']['baseline']['ledger']:
        start_value = D(rules['stake_usdt'])
        finish = start_value * leg['exit_fill'] / leg['entry_fill']
        sign = leg['side']
        adjustment = rules['impact_per_side'] * sign
        # Undo both fill adjustments before extracting slippage from price P&L.
        gross = sign * (finish/(1-adjustment) - start_value/(1+adjustment))
        impact = gross - sign * (finish-start_value)
        fees = (start_value + finish)*rules['fee_per_side']
        equal(gross, leg['gross'])
        equal(impact, leg['slippage'])
        equal(fees, leg['fees'])
        record('WLD', leg['entry_ms'], leg['exit_bar_ms']+rules['bar_minutes']*60000,
               leg['signal_observed_ms'], leg['exit_receipt_ms'], start_value,
               start_value+finish, gross, fees, impact, leg['funding_paid'], leg['net'])

    def peak(rows):
        # Half-open model intervals. Gross notional, no directional netting.
        return max(sum(r['size'] for r in rows if r['start'] <= t < r['end'])
                   for t in {r['start'] for r in rows})

    result = {}
    for book, rows in sorted(ledger.items()):
        sums = {field: sum(row[field] for row in rows)
                for field in ('volume', 'gross', 'fees', 'impact', 'funding_paid', 'net')}
        result[book] = dict(sums, stress=sum(r['gross']-2*(r['fees']+r['impact'])-r['funding_paid']-max(0,r['funding_paid']) for r in rows), trades=len(rows), peak=peak(rows),
            late_entries=sum(r['entry_delay'] > 0 for r in rows),
            late_exits=sum(r['exit_delay'] > 0 for r in rows),
            signed_bp=sums['net']*10000/sums['volume'])
    result['combined_peak'] = peak([r for rows in ledger.values() for r in rows])
    return result


if __name__ == '__main__':
    print(json.dumps(verify(sys.argv[1]), default=lambda x: round(float(x), 10), indent=2))
