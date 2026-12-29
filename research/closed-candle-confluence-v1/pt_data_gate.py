"""PT historical source metadata preflight. Never opens data or authorizes a run.
A complete declaration is not authentic evidence: independent receipt/source
verification and approved time-scope protocol are required outside this module.
The current evaluator remains synthetic-only.
"""
import re
from closed_candle_confluence import BAR_MS, DAY_MS, CUTOFF_MS, SYMBOLS, WARMUP
from pt01_02 import HOLD_MS, LATENCY_MS, QUOTE_WINDOW_MS

INSTRUMENTS = frozenset(f'{s}-USDT-SWAP' for s in SYMBOLS)
HASH = re.compile(r'^[0-9a-f]{64}$')
COMMIT = re.compile(r'^[0-9a-f]{40}$')
SERIES_FIELDS = {'instrument','warmup_bars','final_bars','final_receipts','gap_bars',
                 'bos_opportunities','eligible_quotes','funding_receipts','fee_receipts',
                 'ohlcv_sha256','receipt_sha256','quote_sha256','funding_sha256','fee_sha256'}


def _int(x): return type(x) is int

def _hash(x, pattern=HASH): return isinstance(x,str) and bool(pattern.fullmatch(x))


def preflight(manifest):
    errors=[]
    if not isinstance(manifest,dict):
        manifest={}; errors.append('manifest_not_object')
    venue, start, end, asof = (manifest.get(k) for k in ('venue','start_ms','end_ms','as_of_ms'))
    if not isinstance(venue,str) or not venue.strip(): errors.append('venue_missing')
    # Window aligned to UTC day; receipts available strictly before 2027.
    window = all(_int(x) for x in (start,end,asof)) and 0 <= start < end and end+HOLD_MS+LATENCY_MS+2*QUOTE_WINDOW_MS <= asof < CUTOFF_MS and start%DAY_MS==0 and end%DAY_MS==0
    expected=(end-start)//BAR_MS if window else None
    if not window: errors.append('window_invalid_or_protected')
    if not _hash(manifest.get('source_commit'),COMMIT): errors.append('source_commit_invalid')
    if not _hash(manifest.get('protocol_sha256')): errors.append('protocol_digest_invalid')
    if not _hash(manifest.get('source_review_receipt_sha256')): errors.append('source_review_receipt_missing')
    rows=manifest.get('series')
    if not isinstance(rows,list): rows=[]; errors.append('series_missing')
    seen=set()
    for i, row in enumerate(rows):
        prefix=f'series_{i}'
        if not isinstance(row,dict) or set(row)!=SERIES_FIELDS:
            errors.append(prefix+':schema'); continue
        inst=row['instrument']
        if not isinstance(inst,str) or inst not in INSTRUMENTS or inst in seen:
            errors.append(prefix+':instrument_mixed_duplicate_or_unknown'); continue
        seen.add(inst); prefix=inst
        counts=('warmup_bars','final_bars','final_receipts','gap_bars','bos_opportunities','eligible_quotes','funding_receipts','fee_receipts')
        if not all(_int(row[k]) and row[k]>=0 for k in counts):
            errors.append(prefix+':invalid_counts'); continue
        if row['warmup_bars']<WARMUP: errors.append(prefix+':warmup_incomplete')
        if expected is None or row['final_bars']!=expected or row['final_receipts']!=expected or row['gap_bars']!=0:
            errors.append(prefix+':candle_or_final_receipt_coverage')
        bos=row['bos_opportunities']
        if bos>row['final_bars'] or any(row[k]!=bos for k in ('eligible_quotes','funding_receipts','fee_receipts')):
            errors.append(prefix+':unpaired_execution_cost_or_funding')
        if not all(_hash(row[k]) for k in ('ohlcv_sha256','receipt_sha256','quote_sha256','funding_sha256','fee_sha256')):
            errors.append(prefix+':source_digest_missing')
    if seen!=INSTRUMENTS: errors.append('six_instrument_scope_incomplete')
    return {'status':'BLOCKED_INCOMPLETE_METADATA' if errors else 'METADATA_COMPLETE_UNVERIFIED',
            'expected_final_bars_per_series':expected,'declared_instruments':sorted(seen),
            'errors':errors,'historical_run_authorized':False,'execution_authorized':False,
            'note':'Counts and digests are declarations only. Independent review must authenticate raw bytes, receipt identity/publication/availability, per-opportunity coverage, exact window/outcomes and scope; no data read.'}
