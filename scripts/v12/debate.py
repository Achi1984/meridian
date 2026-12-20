"""Offline LS06 research only. No provider, token or network access.

Use a separate JSON cache. Call votes_for, give export_packets(cache, role)
to each reviewer separately, verify provenance before calling import_votes,
then rerun votes_for. A digest binds data, not reviewer identity. Historical
votes are retrospective, never a forward result. Do not send the cache.
"""
import json
from hashlib import sha256

if __package__:
    from .sweep import _check, _signals
else:
    from sweep import _check, _signals

ROLES = ('bull', 'bear')
FIELDS = ('time', 'open', 'high', 'low', 'close', 'volume')


def _digest(packet):
    return sha256(json.dumps(packet, sort_keys=True, separators=(',', ':'),
                             allow_nan=False).encode()).hexdigest()


def _valid(row, role, time, digest):
    return (isinstance(row, dict) and set(row) == {
        'time', 'input_hash', 'role', 'agent', 'approve', 'reason'}
        and row['role'] == role and row['input_hash'] == digest
        and type(row['time']) is int and row['time'] == time
        and type(row['approve']) is bool
        and all(isinstance(row[k], str) and 0 < len(row[k].strip()) <= limit
                for k, limit in [('agent', 100), ('reason', 500)]))


def _verdict(responses, time, digest):
    if not all(_valid(responses.get(k), k, time, digest) for k in ROLES):
        return None
    for field in ('agent', 'reason'):
        if len({' '.join(responses[k][field].casefold().split()) for k in ROLES}) < 2:
            return None
    return all(responses[k]['approve'] for k in ROLES)


def votes_for(bars, cache):
    """Return only complete decisions, queue up to three oldest pending pairs."""
    _check(bars)
    for record in cache.values():
        record['queued'] = False
    votes, count = {}, 0
    for i, signal in enumerate(_signals(bars, 'LS06')):
        if not signal:
            continue
        t = bars[i]['time']
        packet = dict(version=1, market='BTC', timeframe='15m', time=t,
                      side='long' if signal[0] == 1 else 'short',
                      candles=[{k: row[k] for k in FIELDS} for row in bars[max(0, i-31):i+1]])
        digest = _digest(packet)
        rec = cache.get(str(t))
        if rec is None:
            if count >= 3:
                continue
            rec = cache[str(t)] = dict(packet=packet, input_hash=digest, responses={})
        if digest != rec['input_hash'] or _digest(rec['packet']) != digest:
            rec['verdict'] = None
            continue
        verdict = rec['verdict'] = _verdict(rec['responses'], t, digest)
        if verdict is not None:
            votes[t] = verdict
        elif count < 3:
            rec['queued'] = True
            count += 1
    return votes


def export_packets(cache, role):
    """Export independent requests, no votes, future data, balances or IDs."""
    if role not in ROLES:
        raise ValueError('unknown reviewer role')
    case = 'upside' if role == 'bull' else 'downside'
    prompt = (f'Assess the strongest {case} case from the supplied closed candles only. '
              'Approve the proposed side only with supporting evidence. Veto if uncertain. '
              'Return JSON fields time, input_hash, role, agent (reviewer ID), '
              'approve (boolean), reason (1-500 characters).')
    return [dict(**rec['packet'], input_hash=rec['input_hash'], role=role, prompt=prompt)
            for _, rec in sorted(cache.items(), key=lambda item: int(item[0]))
            if rec.get('queued') and role not in rec['responses']
            and _digest(rec['packet']) == rec['input_hash']][:3]


def import_votes(cache, responses):
    """Atomic validation. Repeated, stale or mismatched votes are rejected."""
    if not isinstance(responses, list):
        raise ValueError('expected response array')
    staged = {}
    for row in responses:
        if not isinstance(row, dict) or row.get('role') not in ROLES:
            raise ValueError('invalid response')
        key, role = str(row.get('time')), row['role']
        rec = cache.get(key)
        if not rec or not rec.get('queued') or _digest(rec['packet']) != rec['input_hash']:
            raise ValueError('no matching active packet')
        pair = staged.setdefault(key, dict(rec['responses']))
        if role in pair or not _valid(row, role, rec['packet']['time'], rec['input_hash']):
            raise ValueError('invalid or duplicate vote')
        pair[role] = dict(row)
        if len(pair) == 2 and _verdict(pair, rec['packet']['time'], rec['input_hash']) is None:
            raise ValueError('independent responses required')
    for key, pair in staged.items():
        rec = cache[key]
        rec['responses'] = pair
        rec['verdict'] = _verdict(pair, int(key), rec['input_hash'])
        rec['queued'] = rec['verdict'] is None
