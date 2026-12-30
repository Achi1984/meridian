"""Optional public-data collection. No GitHub token or authenticated exchange client."""
import argparse
import json
from pathlib import Path
import sys

START = 1795881600000
END = 1797354900000
BAR = 900000


def engine():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'research'))
    import btc_grid_paper
    return btc_grid_paper


def collect(output):
    g = engine()
    bars, rows = g.candles(END, include_metadata=True)
    if len(bars) != 672 + 1637 or rows[-1]['timestamp'] != END - BAR:
        raise ValueError('incomplete BTC-USDT history')
    with output.open('x') as out:
        json.dump(rows, out, sort_keys=True, allow_nan=False)


def replay(rows, final):
    """Reuse the actual simulation, adding one read-only trace per arm and bar."""
    g = engine()
    times = list(range(START - 672 * BAR, END, BAR))
    if [r['timestamp'] for r in rows] != times or final['lastClose'] != END:
        raise ValueError('wrong candle window')
    bars = []
    for r in rows:
        o, h, l, c = bar = tuple(r[k] for k in ('open', 'high', 'low', 'close'))
        if not (r['closed'] is True and 0 < l <= min(o, c) <= max(o, c) <= h):
            raise ValueError('invalid candle')
        bars.append(bar)
    trace = []
    settle = g.settle

    def observe(account, orders, bar, scale, open_buys=None, **options):
        if open_buys is None:  # Training or counterfactual, never an actual ledger entry.
            return settle(account, orders, bar, scale, **options)
        fills = []
        for order in orders:  # Both orders use the same pre-bar inventory.
            probe = account.copy()
            settle(probe, [order], bar, scale)
            if probe['fills'] != account['fills']:
                fills.append(dict(price=order[1], deltaBTC=probe['btc'] - account['btc'],
                                  fee=probe['fees'] - account['fees']))
        before = account.copy()
        value = settle(account, orders, bar, scale, open_buys, **options)
        if (account['fills'] - before['fills'] != len(fills) or
                abs(account['btc'] - before['btc'] - sum(f['deltaBTC'] for f in fills)) > 1e-12):
            raise ValueError('fill reconciliation failed')
        index, arm = divmod(len(trace), 3)
        trace.append(dict(barStart=START + index * BAR, arm=('fixed', 'adaptive', 'model')[arm],
                          orders=orders, scale=scale, fills=fills, cash=account['cash'], btc=account['btc']))
        return value

    g.settle = observe
    try:
        model = g.simulate(bars, include_accounts=True, compare_pauses=True,
                           archive_at=final['archiveAt'])
    finally:
        g.settle = settle
    if len(trace) != final['bars'] * 3 or any(final[k] != v for k, v in model.items()):
        raise ValueError('public candles do not reproduce the archived report')
    return trace


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    collect(parser.parse_args().output)
