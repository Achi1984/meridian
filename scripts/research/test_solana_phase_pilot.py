import hashlib
import json
from pathlib import Path
import socket
import tempfile
import unittest
from urllib.error import URLError
from unittest.mock import patch

import solana_phase_pilot as pilot


class FakeResponse:
    status = 200
    headers = {'Date': 'Fri, 04 Dec 2026 05:30:00 GMT'}

    def __init__(self, body):
        self.body = body
        self.read_limit = None

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, limit):
        self.read_limit = limit
        return self.body[:limit]


class SolanaPhasePilotTests(unittest.TestCase):
    def test_protocol_is_pinned_before_probe(self):
        digest = hashlib.sha256(pilot.PROTOCOL.read_bytes()).hexdigest()
        self.assertEqual(digest, pilot.PROTOCOL_SHA256)

    def test_committed_first_observation_is_an_exact_blocker_receipt(self):
        path = (pilot.ROOT / 'research/solana-phase-pilot/receipts/'
                'solana-phase-pilot-first-observation.json')
        receipt = json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual(receipt['receiptId'], pilot._receipt_id(receipt))
        self.assertEqual(receipt['protocolSha256'], pilot.PROTOCOL_SHA256)
        self.assertEqual(receipt['coverageDecision'], 'BLOCKED')
        self.assertEqual(receipt['probe']['error']['errorMessage'], 'DNS name resolution failed')
        self.assertEqual(receipt['deduplicatedMints'], [])
        self.assertEqual(receipt['matchedPairs'], [])
        self.assertEqual(receipt['quoteObservations'], [])
        self.assertFalse(receipt['outcomeEligibility']['outcomesReported'])
        self.assertFalse(receipt['outcomeEligibility']['bestMintSensitivityReported'])

    def test_profile_rows_are_not_treated_as_phase_membership(self):
        response = FakeResponse(json.dumps([
            {'chainId': 'solana', 'tokenAddress': 'mint', 'stage': 'Migrated'}
        ]).encode())
        times = iter((
            pilot.datetime(2026, 12, 4, 5, 30, 0, tzinfo=pilot.timezone.utc),
            pilot.datetime(2026, 12, 4, 5, 30, 1, tzinfo=pilot.timezone.utc),
        ))
        requested = {}

        def open_url(request, timeout):
            requested.update(url=request.full_url, timeout=timeout,
                             headers=request.header_items())
            return response

        receipt = pilot.probe_phase_coverage(open_url=open_url, clock=lambda: next(times))
        self.assertEqual(receipt['coverageDecision'], 'BLOCKED')
        self.assertEqual(receipt['probe']['profileRows'], 1)
        self.assertEqual(receipt['probe']['phaseFieldsPresent'], ['stage'])
        self.assertEqual(receipt['capturedMembershipPages'], [])
        self.assertEqual(receipt['deduplicatedMints'], [])
        self.assertEqual(requested['url'], pilot.PROBE_URL)
        self.assertEqual(requested['timeout'], 10)
        self.assertNotIn('Authorization', dict(requested['headers']))
        self.assertEqual(response.read_limit, pilot.MAX_RESPONSE_BYTES + 1)
        self.assertFalse(any(receipt['safety'].values()))

    def test_dns_failure_is_recorded_as_a_source_blocker(self):
        times = iter((
            pilot.datetime(2026, 12, 4, 5, 30, 0, tzinfo=pilot.timezone.utc),
            pilot.datetime(2026, 12, 4, 5, 30, 1, tzinfo=pilot.timezone.utc),
        ))

        def fail(_request, timeout):
            self.assertEqual(timeout, 10)
            raise URLError(socket.gaierror(-5, 'temporary name resolution failure'))

        receipt = pilot.probe_phase_coverage(open_url=fail, clock=lambda: next(times))
        self.assertEqual(receipt['coverageDecision'], 'BLOCKED')
        self.assertEqual(receipt['probe']['error']['errorClass'], 'URLError')
        self.assertEqual(receipt['probe']['error']['errorCode'], -5)
        self.assertEqual(receipt['probe']['error']['errorMessage'], 'DNS name resolution failed')

    def test_oversized_profile_response_is_not_parsed(self):
        response = FakeResponse(b' ' * (pilot.MAX_RESPONSE_BYTES + 1))
        times = iter((
            pilot.datetime(2026, 12, 4, 5, 30, 0, tzinfo=pilot.timezone.utc),
            pilot.datetime(2026, 12, 4, 5, 30, 1, tzinfo=pilot.timezone.utc),
        ))
        receipt = pilot.probe_phase_coverage(
            open_url=lambda *_args, **_kwargs: response, clock=lambda: next(times))
        self.assertFalse(receipt['probe']['responseComplete'])
        self.assertEqual(receipt['probe']['responseBytes'], pilot.MAX_RESPONSE_BYTES + 1)
        self.assertEqual(receipt['probe']['error']['errorClass'], 'ResponseTooLarge')
        self.assertIsNone(receipt['probe']['profileRows'])

    def test_receipt_paths_cannot_be_overwritten(self):
        receipt = {
            'coverageDecision': 'BLOCKED',
            'observedAt': '2026-12-04T05:30:01.000Z',
            'probe': {'requestedAt': '2026-12-04T05:30:00.000Z'},
        }
        receipt['receiptId'] = pilot._receipt_id(receipt)
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / 'solana-phase-pilot-first-observation.json'
            pilot.write_receipt(path, receipt, receipt_dir=temp_dir)
            before = path.read_bytes()
            alternate = Path(temp_dir) / 'solana-phase-pilot-duplicate.json'
            with self.assertRaisesRegex(ValueError, 'duplicate pilot receipt'):
                pilot.write_receipt(alternate, receipt, receipt_dir=temp_dir)
            self.assertEqual(path.read_bytes(), before)

    def test_receipts_cannot_backdate_or_repeat_observation_time(self):
        first = {
            'coverageDecision': 'BLOCKED',
            'observedAt': '2026-12-04T05:30:01.000Z',
            'probe': {'requestedAt': '2026-12-04T05:30:00.000Z'},
        }
        first['receiptId'] = pilot._receipt_id(first)
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / 'solana-phase-pilot-first-observation.json'
            pilot.write_receipt(path, first, receipt_dir=temp_dir)
            later = dict(first, observedAt='2026-12-04T05:30:00.500Z')
            later['receiptId'] = pilot._receipt_id(later)
            with self.assertRaisesRegex(ValueError, 'backdate or repeat'):
                pilot.write_receipt(
                    Path(temp_dir) / 'solana-phase-pilot-backdated.json',
                    later, receipt_dir=temp_dir)

    def test_protocol_mismatch_prevents_network_probe(self):
        with patch.object(pilot, 'PROTOCOL_SHA256', '0' * 64):
            with patch.object(pilot._OPENER, 'open') as open_url:
                with self.assertRaisesRegex(ValueError, 'protocol digest mismatch'):
                    pilot.probe_phase_coverage()
                open_url.assert_not_called()


if __name__ == '__main__':
    unittest.main()
