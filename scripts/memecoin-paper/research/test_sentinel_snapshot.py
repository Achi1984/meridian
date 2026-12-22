import unittest

from scanner_snapshot import snapshot


class SentinelSnapshotTest(unittest.TestCase):
    def test_existing_evidence_only(self):
        def collect(emit, **kwargs):
            emit('scannerCandidate', row=dict(mint='a', liquidity=8000, holderTop10Pct=17,
                                               holderUpdatedAt='2026-01-02T03:04:05Z'),
                 asOf=60, quoteAt=88, netResaleUsdc=19.7)
            emit('scannerCandidate', row=dict(mint='b', holderTop10Pct=True), asOf=60)
            emit('scannerSummary', sampled=2, asOf=60)
        first, missing = snapshot(collect, dict)['candidates']
        self.assertEqual(first['liquidityUsd'], 8000)
        self.assertEqual(first['quoteAt'], 88)
        self.assertEqual(first['holderTop10Pct'], 17)
        self.assertEqual(first['holderUpdatedAt'], '2026-01-02T03:04:05Z')
        for field in ('quoteAt', 'liquidityUsd', 'holderTop10Pct', 'holderUpdatedAt'):
            self.assertIsNone(missing[field])
