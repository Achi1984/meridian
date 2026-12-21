"""V12.138. Keep actual blocks and independent counterfactuals separate."""
from collections import Counter
import math
import re


def number(value):
    return type(value) in (float, int) and math.isfinite(value)


def group(rows, now_ms, shadow=False):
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
        if status == 'no_fill' and signal+900000 <= now_ms and net == stress == 0:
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
