"""Reconcile mature Solana paper cohorts and report realized buyer-filter impact."""
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal
import json
from math import isfinite
from pathlib import Path
import sys
from zipfile import ZipFile, BadZipFile

UNIT = 1_000_000
PHASE = 'afterFiveMinutes'
ARMS = ('baseline', 'buyer')
LIMIT = 2_000_000


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def clock(value):
    require(type(value) in (float, int) and isfinite(value), 'invalidTimestamp')
    return value


def arm_journal(events, arm):
    own = [e for e in events if e.get('arm') == arm]
    decisions = [e for e in own if e['event'] in ('entry', 'entrySkipped')]
    require(len(decisions) == 1, 'missingOrDuplicateDecision')
    decision = decisions[0]
    terminal = [e for e in own if e['event'] in ('exit', 'unresolved')]
    require(len(terminal) <= 1, 'duplicateClosure')
    pos = dict(state='skipped', realized=None, decision=decision, terminal=None)
    if decision['event'] == 'entrySkipped':
        require(not terminal, 'closureWithoutEntry')
        return pos
    for field in ('qty', 'debitRaw', 'resaleRaw'):
        require(type(decision[field]) is int and decision[field] > 0, 'invalidEntry')
    pos['state'] = 'open'
    if terminal:
        exit_event = terminal[0]
        require(clock(exit_event['at']) > clock(decision['at'])
                and exit_event['qty'] == decision['qty'], 'inconsistentClosure')
        pos.update(state='unresolved', terminal=exit_event)
        if exit_event['event'] == 'exit':
            require(all(type(exit_event[k]) is int for k in ('bidRaw', 'creditRaw', 'netRaw'))
                    and exit_event['bidRaw'] > 0 and exit_event['creditRaw'] <= exit_event['bidRaw']
                    and exit_event['creditRaw']-decision['debitRaw'] == exit_event['netRaw'],
                    'unreconciledCash')
            pos.update(state='closed', realized=exit_event['netRaw'])
    return pos


def assess(mint, events):
    evid = [e for e in events if e['event'] == 'buyerEvidence']
    require(len(evid) == 1, 'missingOrDuplicateEvidence')
    e = evid[0]
    created = datetime.fromisoformat(e['created'].replace('Z', '+00:00'))
    require(created.tzinfo is not None and clock(e['assessedAt']) >= created.timestamp()+300
            and clock(e['at']) >= e['assessedAt'], 'immatureEvidence')
    status = e['status']
    require(status in ('pass', 'reject', 'unknown'), 'invalidStatus')
    require(isinstance(mint, str) and mint and isinstance(e['pool'], str) and e['pool'],
            'missingIdentity')
    row = dict(mint=mint, pool=e['pool'], assessedAt=e['assessedAt'],
               evidence=status, evidenceReason=e['reason'], executableControl=False,
               controlState='skipped', buyerState='skipped', controlRealizedUsdc=None,
               buyerRealizedUsdc=None, filterImpactUsdc=None)
    unavailable = [x for x in events if x['event'] == 'entryQuoteUnavailable']
    if unavailable:
        require(len(unavailable) == 1 and len(events) == 2 and
                clock(unavailable[0]['at']) >= e['at'], 'conflictingQuoteFailure')
        return dict(row, outcome='quoteUnavailable',
                    skipReason=unavailable[0].get('providerErrorCode', unavailable[0].get('reason')))
    control, buyer = (arm_journal(events, arm) for arm in ARMS)
    a, b = control['decision'], buyer['decision']
    require(clock(a['at']) == clock(b['at']) and a['at'] >= e['at'], 'unmatchedDecisionTime')
    row.update(controlState=control['state'], buyerState=buyer['state'])
    if control['state'] == 'skipped':
        require(buyer['state'] == 'skipped', 'buyerWithoutControl')
        return dict(row, outcome='controlSkipped', skipReason=a['reason'])
    row['executableControl'] = True
    if status == 'pass':
        require(all(a.get(k) == b.get(k) for k in ('event', 'qty', 'debitRaw', 'resaleRaw'))
                and control['state'] == buyer['state'], 'unmatchedPassingArms')
        if control['terminal']:
            keys = ('event', 'at', 'qty', 'bidRaw', 'creditRaw', 'netRaw', 'reason')
            require(all(control['terminal'].get(k) == buyer['terminal'].get(k) for k in keys),
                    'unmatchedPassingExit')
    else:
        require(buyer['state'] == 'skipped' and b['reason'] == 'buyer_'+status,
                'wrongBuyerSkip')
    if control['state'] != 'closed':
        return dict(row, outcome=control['state'])
    net = control['realized']/UNIT
    row['controlRealizedUsdc'] = net
    if status == 'unknown':
        return dict(row, outcome='unavailableEvidence')
    if status == 'pass':
        return dict(row, outcome='matchedPass', buyerRealizedUsdc=net, filterImpactUsdc=0)
    return dict(row, outcome='matchedRejection', filterImpactUsdc=-net)


def read_cohort(path):
    with ZipFile(path) as archive:
        def read(name):
            require(archive.namelist().count(name) == 1 and archive.getinfo(name).file_size <= LIMIT,
                    'missingOrOversizedMember')
            return archive.read(name)
        summary = json.loads(read('liquidity-summary.json'))
        if PHASE not in summary:
            return dict(status='beforeMatureComparison', rows=[])
        require((summary['mode'], summary['unit']) == ('paper', 'USDC'), 'wrongLedger')
        groups = defaultdict(list)
        for line in read('liquidity-study.jsonl').splitlines():
            e = json.loads(line)
            if e.get('phase') == PHASE or PHASE in e.get('phases', []):
                groups[e['mint']].append(e)
        rows = [assess(mint, events) for mint, events in groups.items()]
    for arm, prefix in zip(ARMS, ('control', 'buyer')):
        states = Counter(r[prefix+'State'] for r in rows)
        report = summary[PHASE]['accounts'][arm]
        require(all(report[k] == states[k] for k in ('closed', 'open', 'unresolved'))
                and report['entries'] == states['closed']+states['open']+states['unresolved'],
                'accountCountMismatch')
        net = sum(Decimal(str(r[prefix+'RealizedUsdc'] or 0)) for r in rows)
        require(net == Decimal(str(report['realizedNetUsdc'])), 'accountPnlMismatch')
    require(type(summary['selected']) is int and summary['selected'] >= len(rows), 'invalidCensus')
    return dict(status='verified', rows=rows, selected=summary['selected'],
                withoutMatureEvidence=summary['selected']-len(rows))


def metrics(rows):
    clean = [r for r in rows if r['filterImpactUsdc'] is not None]
    rejected = [Decimal(str(r['filterImpactUsdc'])) for r in clean if r['outcome']=='matchedRejection']
    unknown = [Decimal(str(r['controlRealizedUsdc'])) for r in rows
               if r['outcome'] == 'unavailableEvidence']
    avoided = sum(x for x in rejected if x > 0)
    missed = sum(-x for x in rejected if x < 0)
    return dict(exposures=len(rows), evidence=dict(Counter(r['evidence'] for r in rows)),
                unknownEvidenceReasons=dict(Counter(r['evidenceReason'] for r in rows
                                                    if r['evidence'] == 'unknown')),
                outcomes=dict(Counter(r['outcome'] for r in rows)),
                executableControls=sum(r['executableControl'] for r in rows), cleanClosedPairs=len(clean),
                unknownEvidenceClosedControls=len(unknown),
                unknownEvidenceControlNetUsdc=float(sum(unknown)) if unknown else None,
                realizedRejectedPairs=len(rejected), avoidedLossUsdc=float(avoided) if rejected else None,
                missedGainUsdc=float(missed) if rejected else None,
                realizedFilterImpactUsdc=float(avoided-missed) if clean else None)


def report(directory):
    sources = json.loads((directory/'sources.json').read_text())
    cohorts, all_rows, first_rows = [], [], []
    seen, seen_runs = set(), set()
    for src in sorted(sources, key=lambda x:(x['createdAt'], x['runId'])):
        run_id = src['runId']
        require(type(run_id) is int and run_id not in seen_runs, 'duplicateSourceRun')
        seen_runs.add(run_id)
        if 'input' in src:
            name = f"{run_id}-{src['attempt']}.zip"
            require(name == src['input'], 'invalidArchiveName')
            try:
                cohort = read_cohort(directory/name)
            except (BadZipFile, ValueError, TypeError, KeyError, OSError, OverflowError) as exc:
                cohort = dict(status='invalidArchive', detail=str(exc), rows=[])
        else:
            cohort = dict(status=src['sourceStatus'], rows=[])
        for r in cohort['rows']:
            r['repeatMint'] = r['mint'] in seen
            if not r['repeatMint']:
                first_rows.append(r)
            seen.add(r['mint'])
            all_rows.append(r)
        cohorts.append(dict(src, **cohort))
    return dict(unit='USDC', mode='paper', phase=PHASE, cohortCount=len(cohorts),
                cohortsByStatus=dict(Counter(c['status'] for c in cohorts)),
                allCohortExposures=metrics(all_rows), firstVerifiedExposurePerMint=metrics(first_rows),
                repeatMintExposures=len(all_rows)-len(first_rows), cohorts=cohorts)


if __name__ == '__main__':
    print(json.dumps(report(Path(sys.argv[1])), indent=2, allow_nan=False))
