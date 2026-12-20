import json
import unittest

from debate import export_packets, import_votes, votes_for
from sweep import BAR, _signals


def bars():
    data = [dict(time=i*BAR, open=100, high=101, low=99, close=100, volume=10,
                 private='never export') for i in range(120)]
    for i in range(16, 120, 32):
        data[i]['low'] = 98
    return data


def vote(packet, approve=True):
    return dict(time=packet['time'], input_hash=packet['input_hash'], role=packet['role'],
                agent=packet['role']+'-agent', approve=approve, reason=packet['role']+' view')


class Debate(unittest.TestCase):
    def setUp(self):
        self.cache = {}
        self.assertEqual(votes_for(bars(), self.cache), {})
        self.bull, self.bear = (vote(export_packets(self.cache, k)[0]) for k in ('bull', 'bear'))

    def test_limit_blinding_and_persistence(self):
        packets = export_packets(self.cache, 'bull')
        self.assertEqual([p['time'] for p in packets], [i*BAR for i in [16, 48, 80]])
        self.assertEqual(packets[0]['candles'][-1]['time'], 16*BAR)
        self.assertNotIn('private', json.dumps(packets))
        import_votes(self.cache, [self.bull])
        self.assertNotIn('bull-agent', json.dumps(export_packets(self.cache, 'bear')))
        self.assertEqual(votes_for(bars(), self.cache), {})
        import_votes(self.cache, [self.bear])
        restored = json.loads(json.dumps(self.cache))
        self.assertEqual(votes_for(bars(), restored), {16*BAR: True})
        self.assertEqual([p['time'] for p in export_packets(restored, 'bull')],
                         [i*BAR for i in [48, 80, 112]])
        changed = bars()
        changed[16]['volume'] = 200
        self.assertEqual(votes_for(changed, restored), {})

    def test_veto_and_invalid_responses(self):
        for bad in [dict(agent=self.bull['agent']), dict(reason=self.bull['reason']),
                    dict(input_hash='wrong'), dict(approve='yes')]:
            with self.assertRaises(ValueError):
                import_votes(self.cache, [self.bull, dict(self.bear, **bad)])
            self.assertEqual(len(export_packets(self.cache, 'bull')), 3)
        import_votes(self.cache, [self.bull, dict(self.bear, approve=False)])
        self.assertEqual(votes_for(bars(), self.cache), {16*BAR: False})
        with self.assertRaises(ValueError):
            import_votes(self.cache, [self.bull])

    def test_pending_prior_level_does_not_consume_next(self):
        data = bars()[:34]
        data[16]['low'] = 99
        data[31].update(low=98, close=98)
        data[32]['low'] = 97
        data[33]['low'] = 96
        signals = list(_signals(data, 'LS01'))
        self.assertEqual(signals[32:], [(1, 97), (1, 96)])
