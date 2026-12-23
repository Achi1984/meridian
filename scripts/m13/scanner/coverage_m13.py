"""M13.03: offline quality report and queue for re-checks. No price substitution."""
from collections import Counter
from datetime import datetime
import json
import math
import re
import sys

STEP = 300_000


def timestamp(value):
    try:
        dt = datetime.fromisoformat(value)
        return int(dt.timestamp()*1000) if dt.tzinfo else -1
    except (ValueError, TypeError, OverflowError):
        return -1


def positive(x):
    return type(x) in (float, int) and math.isfinite(x) and x > 0


def window_ok(bars, cutoff):
    if not isinstance(bars, list) or len(bars) != 12:
        return False
    for i, row in enumerate(bars):
        if not isinstance(row, list) or len(row) != 6:
            return False
        t, o, h, low, c, volume = row
        if (t != cutoff - (12-i)*STEP or not all(map(positive, (o, h, low, c)))
                or not low <= min(o,c) <= max(o,c) <= h
                or type(volume) not in (int,float) or not math.isfinite(volume) or volume < 0):
            return False
    return True


def audit(snapshot, report):
    assets = snapshot['assets']
    meta = snapshot['coverage']
    scan = report['scanner']
    now = timestamp(snapshot['observedAt'])
    previous = scan['observed_ms']
    ranks = {a['rank'] for a in assets}
    if (now <= 0 or type(previous) is not int or previous <= 0
            or not 1 <= len(assets) <= 1000 or len(ranks) != len(assets)
            or any(type(n) is not int or not 1 <= n <= 1000 for n in ranks)
            or len({a['id'] for a in assets}) != len(assets)
            or any(not isinstance(a['id'], str) or not a['id'] for a in assets)):
        raise ValueError('invalid snapshot identity or time')
    stale = {}
    reasons = meta.get('alternatePrices', {}).get('unresolved', {})
    blocked = set(meta.get('duplicateIds', [])) | set(scan.get('conflicts', []))
    names = Counter(str(a.get('symbol') or '').upper() for a in assets)
    ambiguous = {str(s).upper() for s in meta.get('duplicateSymbols', {})}
    results = scan['results']
    instruments = Counter(r.get('symbol') for r in results.values())
    expanded = set(scan.get('expanded_ids', []))
    queue = []
    rejected = Counter()
    for a in assets:
        ident = a['id']
        base = str(a.get('symbol') or '').upper()
        age = now - timestamp(a.get('observedAt'))
        if (a.get('fresh') is not True or not positive(a.get('metrics', {}).get('priceUsd'))
                or not 0 <= age <= 1_800_000):
            stale[ident] = reasons.get(ident, 'primary_not_fresh')
        if a['rank'] <= 100 or ident not in expanded:
            continue
        r = results.get(ident, {})
        pair = base + '-USDT'
        if ((a.get('intervals') or {}).get('market') or {}).get('exchange') == 'okx':
            rejected['existing'] += 1
        elif ident in stale:
            rejected['stale'] += 1
        elif not 0 <= now-previous <= 3_600_000:
            rejected['time'] += 1
        elif (ident in blocked or a['rank'] in meta.get('duplicateRanks', [])
                or names[base] != 1 or base in ambiguous or instruments[pair] != 1
                or not re.fullmatch('[A-Z0-9]{1,32}', base) or r.get('symbol') != pair):
            rejected['identity'] += 1
        elif not window_ok(r.get('bars5m'), previous // STEP * STEP):
            rejected['bars'] += 1
        else:
            queue.append(dict(id=ident, rank=a['rank'], check_pair=pair))
    return dict(observed=snapshot['observedAt'], ranked=len(assets), fresh=len(assets)-len(stale),
                missing=sorted(set(range(1,1001))-ranks), stale_counts=dict(Counter(stale.values())),
                stale=stale, reference_ms=previous, excluded=dict(rejected),
                recheck_only=sorted(queue, key=lambda a:a['rank']), execution_allowed=False)


if __name__ == '__main__':
    from pathlib import Path
    snapshot, report = (json.loads(Path(p).read_text()) for p in sys.argv[1:])
    print(json.dumps(audit(snapshot, report), indent=2, ensure_ascii=False))
