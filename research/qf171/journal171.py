"""Rebuild the pinned public journal via QF91. No orders or writes to GitHub."""
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'qf91'))
import ledger


def rebuild(pins):
    refs = {'v12-algo-120': pins['ALGO-120'], 'v12-algo-240': pins['ALGO-240'],
            'paper-dashboard-data': pins['WLD']}
    previous = ledger.pin
    try:
        ledger.pin = refs.__getitem__
        trades, opens, resolved = ledger.snapshot()
    finally:
        ledger.pin = previous
    boundaries = {a: (ledger.raw(resolved[a], 'wld-breakout-forward.json')['next_ms']
                      if a == 'WLD' else ledger.raw(resolved[a], 'state.json')['next'])
                  for a in opens}
    return json.dumps(dict(trades=trades, opens=opens, pins=resolved, boundaries=boundaries),
                      sort_keys=True, allow_nan=False).encode()


if __name__ == '__main__':
    manifest = json.loads(Path(sys.argv[1]).read_text())
    data = rebuild(manifest['pins'])
    if hashlib.sha256(data).hexdigest() != manifest['journal']:
        raise ValueError('journal hash mismatch')
    sys.stdout.buffer.write(data)
