"""Independent, one-budget replay by slicing each owner's occupation interval."""
import numpy as np
import pandas as pd

Q = 900_000
KEYS = ['market', 'bp', 'entry', 'owner']
VALUES = ['size', 'new', 'old']


def _pnl(track, k, size, fee):
    net, price, volume = track
    a, b = k + 1, k + 96
    if volume[a] <= 0 or volume[b] <= 0:
        raise ValueError('missing execution in independent replay')
    # Infer cumulative funding per unit from hypothetical liquidations.
    funding = price - price[0] - fee * (price + price[0]) - net * price[0] / 100
    proceeds = price[b] * (1 - fee) - (funding[b] - funding[a])
    return size * (proceeds / price[a] - 1 - fee)


def _expected(out):
    events = pd.read_csv(out / 'events.csv')
    tracks = np.load(out / 'tracks.npy', mmap_mode='r')
    if tracks.shape != (len(events), 3, 289) or (events.entry + 288 * Q >= 1796083200000).any():
        raise ValueError('invalid paths or calendar')
    for (market, bp), group in events.groupby(['market', 'bp']):
        fee = bp / 10_000
        group = group.sort_values('entry')
        times = group.entry.to_numpy()
        if (np.diff(times) <= 0).any() or (times % (96 * Q) != Q).any():
            raise ValueError('invalid signal clock')
        i = 0
        while i < len(group):
            owner = group.iloc[i]
            track = tracks[owner.name]
            win = track[0, 96] > 0
            j = times.searchsorted(owner.entry + (288 if win else 97) * Q)
            if win:
                cash = np.full(2, 50. + track[0, 97] / 2)
                for other in group.iloc[i+1:j].itertuples():
                    if other.symbol == owner.symbol:
                        continue
                    size = min(50., cash.min() / (1 + fee))
                    if size <= 0:
                        continue
                    age = (other.entry - owner.entry) // Q
                    new = _pnl(tracks[other.Index], 0, size, fee)
                    old = _pnl(track, age, size, fee)
                    yield market, bp, other.entry, owner.entry, size, new, old
                    cash += (new, old)
            i = j


def audit(out, detail):
    """Check all challenger times and both cash ledgers, including absent trades."""
    ref = pd.DataFrame(_expected(out), columns=KEYS + VALUES)
    actual = detail[KEYS + VALUES].sort_values(KEYS).reset_index(drop=True)
    pd.testing.assert_frame_equal(actual[KEYS], ref[KEYS], check_dtype=False, check_exact=True)
    for frame in [actual, ref]:
        if not np.isfinite(frame[VALUES].to_numpy()).all():
            raise ValueError('nonfinite trade')
    np.testing.assert_allclose(actual[VALUES], ref[VALUES], rtol=0, atol=1e-7)
    return len(ref)
