import unittest
from insentos_shadow import DAY, FEE, SIZE, USDC, phase_signal, update


def candidate(mint='mint', **kwargs):
    row = dict(mint=mint, dex='pump-fun', firstPoolAt='1970-01-01T00:01:00Z',
               volume=50, marketCapUsd=None)
    row.update(kwargs)
    return dict(row=row, asOf=120, shortlistRank=1)


class ShadowTest(unittest.TestCase):
    def test_proxy_boundaries(self):
        for fields, expected in [
            ({}, ('newPair5m', True)),
            ({'volume': 49}, ('newPair5m', False)),
            ({'dex': 'pumpswap'}, ('unknown', None)),
            ({'bondingCurve': 80}, ('finalStretchProxy', None)),
            ({'bondingCurve': 80, 'marketCapUsd': 10000}, ('finalStretchProxy', True)),
            ({'dex': 'pumpswap', 'graduatedAt': '1970-01-01T00:01:30Z',
              'marketCapUsd': 29999}, ('migrated', False)),
        ]:
            self.assertEqual(phase_signal(candidate(**fields)['row'], 120), expected)

    def test_same_size_and_first_signal(self):
        calls = []
        def quote(src, dst, amount):
            calls.append((src, dst, amount))
            return 123 if src == USDC else 2*SIZE + 2*FEE
        state = update({}, [candidate()], 120, quote, lambda: 120)
        update(state, [candidate()], 180, quote, lambda: 180)
        self.assertEqual(calls, [(USDC,'mint',SIZE), ('mint',USDC,123), ('mint',USDC,123)])
        for signal in state['signals'].values():
            self.assertEqual(signal['hitAt'], {'2':120})
        update(state, [], DAY+120, quote, lambda: DAY+120)
        self.assertEqual(state['completed']['clipProxy']['hits']['2'], 1)

    def test_unquotable_kept_in_denominator(self):
        def missing(*args):
            raise ValueError('no route')
        state = update({}, [candidate()], 120, missing, lambda: 120)
        update(state, [], DAY+120, missing, lambda: DAY+120)
        for arm in state['completed'].values():
            self.assertEqual((arm['alerts'], arm['withoutSell'], arm['hits']['100']), (1,1,0))
