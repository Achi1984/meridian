"""Public data receipt for deterministic BTC DCA offline studies."""
import hashlib
import json
import sys
from pathlib import Path

from btc_compound_paper import HOUR, SYMBOL, series
from btc_regime_year_stress import START, WARMUP, archive_rows, funding_month

END = 1767225600000  # 2026-01-01 00:00 UTC


def collect():
    candles = series(START-WARMUP, END)
    rates, archives = {}, []
    months = [f'{year}-{month:02}' for year in (2024, 2025) for month in range(1, 13)]
    for month in [*months, '2026-01']:
        if month == '2026-01' and END-8*HOUR in rates:
            break
        data, receipt = funding_month(month)
        archives.append(receipt)
        for t, rate in archive_rows(data):
            if START <= t < END:
                if t in rates and rates[t] != rate:
                    raise ValueError('conflicting funding receipts')
                rates[t] = rate
    if set(range(START, END, 8*HOUR)) - rates.keys():
        raise ValueError('missing eight-hour funding receipts')
    return dict(instrument=SYMBOL, candles=[[t,*bar] for t,bar in sorted(candles.items())],
                funding=sorted(rates.items()), archives=archives)


if __name__ == '__main__':
    data = json.dumps(collect(), separators=(',', ':'), allow_nan=False).encode()
    Path(sys.argv[1]).write_bytes(data)
    print('input sha256', hashlib.sha256(data).hexdigest())
