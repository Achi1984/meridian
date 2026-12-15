"""Entry evidence for a strict, pool-specific PumpSwap LP burn filter."""
import base64
import hashlib
import json
from datetime import datetime
from math import isfinite
from urllib.request import Request, urlopen

from newcomer_research import ERRORS

PROGRAM = 'pAMMBay6oceH9fJKBRHGP5D4bD4sWpmSwMn52FMfXEA'
TOKEN_PROGRAMS = {'TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA',
                  'TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb'}
ALPHABET = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'


def address(raw):
    n = int.from_bytes(raw, 'big')
    result = ''
    while n:
        n, digit = divmod(n, 58)
        result = ALPHABET[digit] + result
    return '1' * (len(raw) - len(raw.lstrip(b'\x00'))) + result


def accounts(keys):
    data = json.dumps(dict(jsonrpc='2.0', id=1, method='getMultipleAccounts',
                           params=[keys, dict(encoding='base64', commitment='confirmed')])).encode()
    with urlopen(Request('https://api.mainnet-beta.solana.com', data=data,
                         headers={'Content-Type':'application/json'}), timeout=5) as response:
        return json.load(response)['result']


def pool_fields(account, row):
    raw = base64.b64decode(account['data'][0], validate=True)
    if (account['owner'] != PROGRAM or len(raw) < 211
            or raw[:8] != hashlib.sha256(b'account:Pool').digest()[:8]
            or address(raw[43:75]) != row['mint'] or address(raw[75:107]) != row['quote']):
        raise ValueError('pool identity')
    return address(raw[107:139]), address(raw[139:171]), int.from_bytes(raw[203:211], 'little')


def evidence(row, now, read=accounts):
    pct = row.get('holderTop10Pct')
    try:
        stamp = datetime.fromisoformat(row['holderUpdatedAt'])
        fresh = stamp.tzinfo is not None and 0 <= now-stamp.timestamp() <= 300
    except (KeyError, ValueError, TypeError):
        fresh = False
    valid = fresh and type(pct) in (float, int) and isfinite(pct) and 0 <= pct <= 100
    out = dict(pool=row.get('pool'), holderSource='Jupiter audit.topHoldersPercentage',
               holderUpdatedAt=row.get('holderUpdatedAt'), holderTop10Pct=pct if valid else None,
               holderPass=pct < 25 if valid else None, lpBurnPass=None,
               lpSource='Solana RPC confirmed PumpSwap pool and LP mint',
               observedAt=now)
    if row.get('dex') == 'pumpswap':
        try:
            pool = row['pool']
            lp, _, _ = pool_fields(read([pool])['value'][0], row)
            same = read([pool, lp])
            lp2, vault, issued = pool_fields(same['value'][0], row)
            mint = same['value'][1]
            raw = base64.b64decode(mint['data'][0], validate=True)
            if (lp2 != lp or mint['owner'] not in TOKEN_PROGRAMS or len(raw) < 82
                    or raw[45] != 1 or issued == 0):
                raise ValueError('LP mint evidence')
            supply = int.from_bytes(raw[36:44], 'little')
            if supply > issued:
                raise ValueError('LP supply mismatch')
            authority_tag = int.from_bytes(raw[:4], 'little')
            if authority_tag not in (0, 1):
                raise ValueError('invalid mint authority')
            out.update(lpMintAuthority=address(raw[4:36]) if authority_tag else None,
                       lpMint=lp, baseVault=vault, slot=same['context']['slot'],
                       issuedAtoms=str(issued), circulatingAtoms=str(supply), lpBurnPass=supply == 0)
        except ERRORS as exc:
            out['lpError'] = type(exc).__name__
    checks = (out['holderPass'], out['lpBurnPass'])
    out['status'] = 'fail' if False in checks else 'pass' if all(checks) else 'unknown'
    return out
