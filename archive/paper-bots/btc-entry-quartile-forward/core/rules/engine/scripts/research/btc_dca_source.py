"""Public data receipt for deterministic BTC DCA offline studies."""
from datetime import datetime, timezone
import hashlib
import json
import sys
from pathlib import Path

from btc_compound_paper import HOUR, SYMBOL, series
from btc_regime_year_stress import START, WARMUP, archive_rows, funding_month

END = 1767225600000  # 2026-01-01 00:00 UTC


def collect(start=START, end=END):
    candles = series(start-WARMUP, end)
    rates, archives = {}, []
    first = datetime.fromtimestamp(start/1000, timezone.utc)
    last = datetime.fromtimestamp(end/1000, timezone.utc)
    def month_number(stamp):
        return 12*stamp.year+stamp.month-1
    for index in range(month_number(first), month_number(last)+1):
        if index == month_number(last) and end-8*HOUR in rates:
            break
        year, zero_based_month = divmod(index, 12)
        month = f'{year}-{zero_based_month+1:02}'
        data, receipt = funding_month(month)
        archives.append(receipt)
        for t, rate in archive_rows(data):
            if start <= t < end:
                if t in rates and rates[t] != rate:
                    raise ValueError('conflicting funding receipts')
                rates[t] = rate
    if set(range(start, end, 8*HOUR)) - rates.keys():
        raise ValueError('missing eight-hour funding receipts')
    return dict(instrument=SYMBOL, candles=[[t,*bar] for t,bar in sorted(candles.items())],
                funding=sorted(rates.items()), archives=archives)


if __name__ == '__main__':
    data = json.dumps(collect(), separators=(',', ':'), allow_nan=False).encode()
    Path(sys.argv[1]).write_bytes(data)
    print('input sha256', hashlib.sha256(data).hexdigest())
