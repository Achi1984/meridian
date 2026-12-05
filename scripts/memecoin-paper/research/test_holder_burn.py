import base64
import hashlib
import unittest

from holder_burn import PROGRAM, TOKEN_PROGRAMS, address, evidence
from insentos_shadow import DAY, SIZE, USDC, update
from test_insentos_shadow import candidate


class HolderBurnTests(unittest.TestCase):
    def evidence(self, pct=24.99, supply=0, issued=20, now=120, owner=PROGRAM):
        raw = bytearray(211)
        raw[:8] = hashlib.sha256(b'account:Pool').digest()[:8]
        raw[203:211] = issued.to_bytes(8, 'little')
        mint = bytearray(82)
        mint[45] = 1
        mint[36:44] = supply.to_bytes(8, 'little')
        def account(data, program):
            return dict(owner=program, data=[base64.b64encode(data).decode(), 'base64'])
        def read(keys):
            return dict(value=[account(raw, owner), account(mint, sorted(TOKEN_PROGRAMS)[0])],
                        context=dict(slot=15))
        row = dict(dex='pumpswap', pool='p', mint=address(bytes(32)), quote=address(bytes(32)),
                   holderTop10Pct=pct, holderUpdatedAt='1970-01-01T00:02:00Z')
        return evidence(row, now, read)

    def test_strict_boundaries(self):
        self.assertEqual(self.evidence()['status'], 'pass')
        self.assertEqual(self.evidence(pct=25)['status'], 'fail')
        self.assertEqual(self.evidence(supply=1)['status'], 'fail')
        self.assertEqual(self.evidence(issued=0)['status'], 'unknown')
        self.assertEqual(self.evidence(now=500)['status'], 'unknown')
        self.assertEqual(self.evidence(owner='wrong')['status'], 'unknown')

    def test_rejected_entries_keep_full_quote_history(self):
        checks = []
        def audit(row, now):
            checks.append(now)
            return dict(status='fail')
        def probe(src, dst, qty):
            return 500 if src == USDC else SIZE//3
        state = update({}, [candidate()], 120, probe, lambda:120, audit)
        update(state, [], 180, lambda *args:3*SIZE, lambda:180, audit)
        update(state, [], DAY+120, probe, lambda:DAY+120, audit)
        self.assertEqual(checks, [120])
        for arm in ('meridian', 'clipProxy'):
            self.assertEqual(state['holderBurnCompleted'][arm]['fail'],
                             dict(alerts=1, withoutSell=0, hit2x=1, loss50=1))
