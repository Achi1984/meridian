from io import BytesIO
from urllib.error import HTTPError
import unittest
from insentos_shadow import DAY, FEE, SIZE, USDC, quote_failure, phase_signal, update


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

    def test_quote_failure_classification(self):
        for status, body, expected in [
            (400, b'{"errorCode":"NO_ROUTES_FOUND"}', 'noRoute'),
            (400, b'{"error":"unrelated"}', 'unknown'),
            (400, b'not JSON', 'unknown'),
            (429, b'', 'rateLimited'),
            (503, b'{"errorCode":"NO_ROUTES_FOUND"}', 'providerUnavailable'),
        ]:
            exc = HTTPError('https://example.invalid', status, '', {}, BytesIO(body))
            with exc:
                result = quote_failure(exc)
            self.assertEqual((result['httpStatus'], result['category']), (status, expected))
        self.assertEqual(quote_failure(TimeoutError())['category'], 'transportError')

    def test_unclassified_legacy_failures_are_preserved(self):
        def probe(src, dst, amount):
            if src == USDC:
                return 123
            raise HTTPError('https://example.invalid', 400, '', {},
                            BytesIO(b'{"errorCode":"NO_ROUTES_FOUND"}'))
        state = update({}, [candidate()], 120, probe, lambda:120)
        for signal in state['signals'].values():
            self.assertEqual(signal.pop('classifiedSellFailures'), {'noRoute':1})
        update(state, [], 180, probe, lambda:180)
        for signal in state['signals'].values():
            self.assertEqual(signal['failedSells'], 2)
            self.assertEqual(signal['classifiedSellFailures'], {'noRoute':1})
            self.assertIsNone(signal['bestNetAtoms'])

        update(state, [], 240, lambda *args: SIZE, lambda:240)
        update(state, [], DAY+120, probe, lambda:DAY+120)
        update(state, [], DAY+130, probe, lambda:DAY+130)
        rows = state['completedNoRouteSignals']
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual((row['mint'], row['noRouteProbes'], row['failedSells'],
                              row['sellProbes'], row['everHadSellQuote']),
                             ('mint', 1, 2, 3, True))
