"""Manually audit documented Solana phase-list coverage; never sample a fallback universe."""
import argparse
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import hashlib
import json
from pathlib import Path
import socket
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / 'docs/strategy-lab/SOLANA_PROSPECTIVE_PILOT_PROTOCOL.md'
PROTOCOL_SHA256 = '146ca0de3f177ac1ba840fdf1d1a4524f39566f895242e8ccb654eb4c1174a9d'
RECEIPT_DIR = ROOT / 'research/solana-phase-pilot/receipts'
DOCUMENTATION_URL = 'https://docs.dexscreener.com/api/reference'
PROBE_URL = 'https://api.dexscreener.com/token-profiles/latest/v1'
MAX_RESPONSE_BYTES = 1_000_000
TIMEOUT_SECONDS = 10
PHASES = ('New Pairs', 'Final Stretch', 'Migrated')


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


_OPENER = build_opener(_NoRedirect)


def _now():
    return datetime.now(timezone.utc)


def _iso(value):
    return value.astimezone(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')


def _source_time(headers):
    try:
        stamp = parsedate_to_datetime(headers.get('Date'))
        if stamp.tzinfo is None:
            return None
        return _iso(stamp)
    except (TypeError, ValueError, OverflowError):
        return None


def _receipt_id(receipt):
    content = {key: value for key, value in receipt.items() if key != 'receiptId'}
    encoded = json.dumps(content, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(encoded.encode()).hexdigest()


def _parse_time(value):
    if not isinstance(value, str):
        raise ValueError('receipt has no observation time')
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError as exc:
        raise ValueError('receipt has an invalid observation time') from exc
    if parsed.tzinfo is None:
        raise ValueError('receipt observation time is missing a timezone')
    return parsed.astimezone(timezone.utc)


def _error_fields(error):
    reason = error.reason if isinstance(error, URLError) else error
    fields = {'errorClass': type(error).__name__}
    if isinstance(reason, socket.gaierror):
        fields.update(errorCode=reason.errno, errorMessage='DNS name resolution failed')
    elif isinstance(reason, TimeoutError):
        fields['errorMessage'] = 'request timed out'
    else:
        fields['errorMessage'] = 'documented endpoint could not be read'
    return fields


def probe_phase_coverage(*, open_url=None, clock=_now):
    """Probe only the documented profile endpoint and always fail closed on phase coverage."""
    protocol_bytes = PROTOCOL.read_bytes()
    protocol_digest = hashlib.sha256(protocol_bytes).hexdigest()
    if protocol_digest != PROTOCOL_SHA256:
        raise ValueError('preregistered protocol digest mismatch')

    requested_at = clock()
    request = Request(PROBE_URL, headers={
        'Accept': 'application/json',
        'User-Agent': 'Meridian-Solana-Research/1.0',
    })
    opener = open_url or _OPENER.open
    source_time = None
    status = None
    response_hash = None
    response_bytes = 0
    response_complete = False
    profile_rows = None
    phase_fields = []
    error = None

    try:
        with opener(request, timeout=TIMEOUT_SECONDS) as response:
            status = response.status
            source_time = _source_time(response.headers)
            body = response.read(MAX_RESPONSE_BYTES + 1)
            response_bytes = len(body)
            response_complete = response_bytes <= MAX_RESPONSE_BYTES
            response_hash = hashlib.sha256(body).hexdigest()
            if not response_complete:
                error = {'errorClass': 'ResponseTooLarge',
                         'errorMessage': 'response exceeded the 1 MB limit'}
            elif status == 200:
                try:
                    payload = json.loads(body)
                except (UnicodeDecodeError, json.JSONDecodeError):
                    error = {'errorClass': 'InvalidJSON',
                             'errorMessage': 'profile response was not valid JSON'}
                else:
                    if isinstance(payload, list):
                        profile_rows = len(payload)
                        phase_fields = sorted({
                            key for row in payload if isinstance(row, dict)
                            for key in row if key.lower() in ('phase', 'stage', 'membership')
                        })
                    else:
                        error = {'errorClass': 'UnexpectedSchema',
                                 'errorMessage': 'profile response was not a list'}
    except HTTPError as exc:
        status = exc.code
        source_time = _source_time(exc.headers or {})
        error = {'errorClass': 'HTTPError',
                 'errorMessage': f'documented endpoint returned HTTP {exc.code}'}
    except (URLError, TimeoutError, OSError) as exc:
        error = _error_fields(exc)

    received_at = clock()
    if received_at < requested_at:
        raise ValueError('local clock moved backwards during source probe')
    probe = {
        'documentationUrl': DOCUMENTATION_URL,
        'url': PROBE_URL,
        'requestedAt': _iso(requested_at),
        'sourceTime': source_time,
        'receivedAt': _iso(received_at),
        'httpStatus': status,
        'responseBytes': response_bytes,
        'responseComplete': response_complete,
        'responseSha256': response_hash,
        'profileRows': profile_rows,
        'phaseFieldsPresent': phase_fields,
        'error': error,
    }
    receipt = {
        'schema': 'MERIDIAN_SOLANA_PHASE_PILOT_BLOCKER_V1',
        'protocolSha256': protocol_digest,
        'observedAt': _iso(received_at),
        'coverageDecision': 'BLOCKED',
        'blocker': (
            'The documented token-profile endpoint is not a paginated membership '
            'source for New Pairs, Final Stretch, or Migrated. No substitute universe '
            'was sampled.'
        ),
        'requiredPhases': list(PHASES),
        'missingRows': [
            {'phase': phase, 'status': 'UNAVAILABLE',
             'reason': 'no documented exact phase-membership page source'}
            for phase in PHASES
        ],
        'capturedMembershipPages': [],
        'deduplicatedMints': [],
        'matchedPairs': [],
        'quoteObservations': [],
        'lifecycle': {
            'entryStatus': 'NOT_RECORDED_COVERAGE_BLOCKED',
            'exitDueStatus': 'NOT_DUE_COVERAGE_BLOCKED',
            'exitStatus': 'NOT_VERIFIED_COVERAGE_BLOCKED',
            'status': 'NOT_STARTED_COVERAGE_BLOCKED',
        },
        'outcomeEligibility': {
            'matchedPairs': 0,
            'minimumPairs': 10,
            'minimumUtcDates': 3,
            'outcomesReported': False,
            'bestMintSensitivityReported': False,
        },
        'safety': {
            'walletAccessed': False,
            'signaturesCreated': False,
            'ordersSubmitted': False,
            'capitalAllocated': False,
            'quotesCollected': False,
            'schedulerEnabled': False,
        },
        'probe': probe,
    }
    receipt['receiptId'] = _receipt_id(receipt)
    return receipt


def write_receipt(path, receipt, *, receipt_dir=None):
    """Create one immutable, monotonic receipt in the pilot receipt registry."""
    target = Path(path)
    registry = Path(receipt_dir) if receipt_dir is not None else RECEIPT_DIR
    registry.mkdir(parents=True, exist_ok=True)
    if target.parent.resolve() != registry.resolve():
        raise ValueError('receipt must be stored in the pilot receipt registry')
    if not target.name.startswith('solana-phase-pilot-') or target.suffix != '.json':
        raise ValueError('receipt filename must use the solana-phase-pilot- prefix')
    if receipt.get('receiptId') != _receipt_id(receipt):
        raise ValueError('receipt digest mismatch')
    observed_at = _parse_time(receipt.get('observedAt'))
    prior_times = []
    for existing in sorted(registry.glob('solana-phase-pilot-*.json')):
        try:
            previous = json.loads(existing.read_text(encoding='utf-8'))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError('existing pilot receipt is unreadable') from exc
        if previous.get('receiptId') != _receipt_id(previous):
            raise ValueError('existing pilot receipt digest mismatch')
        if previous['receiptId'] == receipt['receiptId']:
            raise ValueError('duplicate pilot receipt')
        prior_times.append(_parse_time(previous.get('observedAt')))
    if prior_times and observed_at <= max(prior_times):
        raise ValueError('pilot receipt would backdate or repeat an observation')

    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(receipt, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n'
    with target.open('x', encoding='utf-8') as stream:
        stream.write(payload)
        stream.flush()
    return target


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True,
                        help='new receipt path; existing files are never overwritten')
    args = parser.parse_args(argv)
    receipt = probe_phase_coverage()
    write_receipt(args.output, receipt)
    print(json.dumps({
        'coverageDecision': receipt['coverageDecision'],
        'protocolSha256': receipt['protocolSha256'],
        'receipt': str(args.output),
        'blocker': receipt['blocker'],
    }, sort_keys=True))


if __name__ == '__main__':
    main()
