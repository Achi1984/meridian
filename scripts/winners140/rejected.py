"""V12.138. Keep actual blocks and independent counterfactuals separate."""
from collections import Counter
import math
import re


def number(value):
    return type(value) in (float, int) and math.isfinite(value)


def verified(row, now):
    if not all(re.fullmatch('[a-f0-9]{64}',str(row.get(k))) for k in ('decision_sha256','tape_sha256')):
        return False
    if row['status']=='no_fill':
        return (number(row.get('net_usdt')) and number(row.get('stress_usdt'))
                and row['net_usdt']==row['stress_usdt']==0 and row['signal']+900000<=now)
    entry, out, fees, funding, net, stress = (row.get(k) for k in (
        'entry_notional_usdt','exit_notional_usdt','fees_usdt','funding_paid_usdt',
        'net_usdt','stress_usdt'))
    first, exit_ms, t = row.get('first_fill_ms'), row.get('exit_ms'), row['signal']
    if (row['status']!='closed_modeled' or row.get('funding_mark')!='settlement_minute_open_proxy'
            or type(first) is not int or type(exit_ms) is not int
            or not t < first < t+900000 or not t+28800000 <= exit_ms <= min(t+28830000,now)
            or not all(number(x) for x in (entry,out,fees,funding,net,stress))
            or not (0 < entry <= 1000 and out > 0 and fees > 0)):
        return False
    return (abs(entry*.0002 + out*.0007 - fees) <= 1e-8
            and abs(out-entry-fees-funding-net) <= 1e-8
            and abs(net-fees-stress) <= 1e-8)


def group(rows, now_ms, shadow=False, cutoff=None):
    counts, results, excluded = Counter(), [], Counter()
    seen = set()
    for row in rows:
        if not shadow and row.get('action') != 'blocked':
            continue
        coin, signal, reason = (row.get(k) for k in ('coin', 'signal', 'reason'))
        if not (isinstance(coin, str) and re.fullmatch('[A-Z0-9]{1,24}', coin)
                and type(signal) is int and 0 < signal <= now_ms and signal % 900000 == 0
                and isinstance(reason, str) and reason):
            raise ValueError('invalid rejection identity')
        if shadow and (row.get('source') != 'independent_shadow' or
                       (cutoff is not None and not cutoff-90*86400000<=signal<=cutoff)):
            excluded['unverified_source_or_time'] += 1
            continue
        if (coin, signal) in seen:
            raise ValueError('duplicate rejection')
        seen.add((coin, signal))
        counts[reason] += 1
        if reason != 'marketable':
            excluded['other_gate'] += 1
            continue
        if not shadow:
            excluded['original_without_receipts'] += 1
            continue
        status = row.get('status')
        net, stress = row.get('net_usdt'), row.get('stress_usdt')
        if status in ('no_fill','closed_modeled') and not verified(row,now_ms):
            excluded['unvalued_or_pending'] += 1
        elif status == 'no_fill':
            excluded['no_fill'] += 1
        elif (status == 'closed_modeled' and signal+28800000 <= now_ms
              and number(net) and number(stress) and stress <= net):
            results.append(dict(coin=coin, signal=signal, net_usdt=net, stress_usdt=stress,
                                funding_mark=row.get('funding_mark')))
        else:
            excluded['unvalued_or_pending'] += 1
    return dict(blocks=len(seen), reasons=dict(counts), excluded=dict(excluded),
                coins=dict(Counter(c for c,_ in seen)), valued=len(results),
                foregone_positive_usdt=math.fsum(max(0,r['net_usdt']) for r in results) if results else None,
                avoided_loss_usdt=math.fsum(max(0,-r['net_usdt']) for r in results) if results else None,
                delta_usdt=math.fsum(r['net_usdt'] for r in results) if results else None,
                stress_delta_usdt=math.fsum(r['stress_usdt'] for r in results) if results else None,
                examples=sorted(results,key=lambda r:r['signal'],reverse=True)[:10])
