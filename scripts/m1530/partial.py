"""M15.29. Split a 250 USDT short into two equal exit legs."""
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'm1525'))
from run25 import replay


def partial(row, kind, bp, slip, replay_fn=replay):
    """Return full hourly ledger, aggregate accounting and exit reason.

    The first half may close at the target. The remaining half retains the
    original stop and time horizon. Both halves obey an earlier protective exit.
    """
    base, last, reason = replay_fn(row, kind, bp, slip)
    target, first, event = replay_fn(row, 'target', bp, slip)
    if event != 'target' or first['hour'] > last['hour']:
        return base, last, reason
    # A stop triggered inside the target fill bar affects only the second
    # half. An opening gap through the stop already wins in both replays.
    if first['hour'] == last['hour'] and reason != 'stop':
        return base, last, reason
    padded = np.pad(target, (0, len(base) - len(target)), mode='edge')
    combined = {k: (first[k] + last[k]) / 2 for k in ('price','credit','fees','net')}
    combined['hour'] = last['hour']
    return (base + padded) / 2, combined, 'partial+' + reason
