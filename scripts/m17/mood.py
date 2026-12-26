"""M17.04 offline hourly market labels, no trading instructions.

Assumptions for research, not calibrated or validated thresholds. Input is a
single instrument's consecutive, completed UTC hourly closes. A row is known
only AFTER its timestamp. Never execute against that same close. 24-hour
simple trend and realized volatility (root sum of squared hourly log returns,
no annualization) are fractions. Priority: 24h loss >=5% -> FREE_FALL,
volatility >=4% -> NERVOUS, absolute trend >=1% and directional efficiency
>=0.30 -> CALM, otherwise RANGING. Direction is given separately by trend.
Two consecutive labels are needed even for the first classification. The raw
label exposes sudden stress before confirmation. This is not a safety switch.
UNKNOWN covers warm-up and initial confirmation. No interpolation or sorting.
CLI: python mood.py input.csv > phases.csv  (input columns: time,close)
"""
import argparse
import csv
import math
import sys
from collections import deque
from datetime import datetime, timedelta, timezone

HOUR = timedelta(hours=1)
# Vienna is UTC+1 at the reserved year boundary.
CUTOFF = datetime(2026, 12, 31, 23, tzinfo=timezone.utc)
FIELDS = ('time', 'close', 'trend', 'volatility', 'raw', 'phase', 'changed', 'reason')


def classify(prices):
    logs = [math.log(p) for p in prices]
    steps = [b - a for a, b in zip(logs, logs[1:])]
    trend = prices[-1] / prices[0] - 1
    if not math.isfinite(trend):
        raise ValueError('invalid trend')
    volatility = math.sqrt(math.fsum(x*x for x in steps))
    distance = math.fsum(map(abs, steps))
    efficiency = abs(logs[-1]-logs[0]) / distance if distance else 0
    if trend <= -.05:
        return trend, volatility, 'FREE_FALL', '24h loss >= 5%'
    if volatility >= .04:
        return trend, volatility, 'NERVOUS', '24h realized volatility >= 4%'
    if abs(trend) >= .01 and efficiency >= .3:
        return trend, volatility, 'CALM', 'directional trend'
    return trend, volatility, 'RANGING', 'weak or reversing trend'


def detect(rows):
    prices = deque(maxlen=25)
    previous = None
    phase = 'UNKNOWN'
    last_raw = None
    result = []
    for i, row in enumerate(rows, 1):
        try:
            stamp = datetime.fromisoformat(row['time'].replace('Z', '+00:00'))
            if (stamp.utcoffset() != timedelta(0) or stamp >= CUTOFF
                    or stamp.minute or stamp.second or stamp.microsecond
                    or (previous is not None and stamp - previous != HOUR)):
                raise ValueError
            if isinstance(row['close'], bool):
                raise ValueError
            price = float(row['close'])
            if not math.isfinite(price) or price <= 0:
                raise ValueError
        except (ValueError, KeyError, TypeError, AttributeError, OverflowError) as exc:
            raise ValueError(f'invalid UTC hour, continuity or price at row {i}') from exc
        previous = stamp
        prices.append(price)
        old = phase
        trend = volatility = None
        raw, reason = 'UNKNOWN', 'warm-up'
        if len(prices) == prices.maxlen:
            trend, volatility, raw, reason = classify(prices)
            if raw != phase:
                if raw == last_raw:
                    phase = raw
                    reason += ' (confirmed)'
                else:
                    reason += ' (pending)'
            last_raw = raw
        result.append(dict(time=stamp.isoformat(), close=price, trend=trend,
                           volatility=volatility, raw=raw, phase=phase,
                           changed=old != phase, reason=reason))
    if not result:
        raise ValueError('empty series')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    args = parser.parse_args()
    try:
        with open(args.source, encoding='utf-8-sig', newline='') as source:
            reader = csv.DictReader(source)
            if reader.fieldnames != ['time', 'close']:
                raise ValueError('expected time,close')
            report = detect(reader)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    writer = csv.DictWriter(sys.stdout, fieldnames=FIELDS, lineterminator='\n')
    writer.writeheader()
    writer.writerows(report)
