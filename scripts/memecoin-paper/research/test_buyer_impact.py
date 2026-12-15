from datetime import datetime, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from buyer_impact import PHASE, assess, metrics, read_cohort, report

MINT = 'mint'
CREATED = datetime.fromtimestamp(1000, timezone.utc).isoformat()


def journal(status='reject', net=-3_000_000, state='closed'):
    evidence = dict(event='buyerEvidence', mint=MINT, pool='pool', status=status,
                    phases=[PHASE], reason='fixture', created=CREATED, at=1301, assessedAt=1300)
    entry = dict(event='entry', mint=MINT, phase=PHASE, at=1302, qty=100,
                 debitRaw=20_050_000, resaleRaw=20_000_000)
    if state == 'noRoute':
        return [evidence, dict(event='entryQuoteUnavailable', mint=MINT, phases=[PHASE],
                               at=1302, providerErrorCode='NO_ROUTES_FOUND')]
    rows = [evidence, dict(entry, arm='baseline')]
    if status == 'pass':
        rows.append(dict(entry, arm='buyer'))
    else:
        rows.append(dict(event='entrySkipped', mint=MINT, arm='buyer', phase=PHASE,
                         at=1302, reason='buyer_'+status))
    if state == 'closed':
        terminal = dict(event='exit', mint=MINT, qty=100, phase=PHASE, at=1390, reason='stop',
                        bidRaw=20_100_000+net, creditRaw=20_050_000+net, netRaw=net)
    elif state == 'unresolved':
        terminal = dict(event='unresolved', mint=MINT, qty=100, phase=PHASE, at=2110)
    else:
        return rows
    return rows+[dict(terminal, arm=arm) for arm in (('baseline','buyer') if status=='pass' else ('baseline',))]


def archive(path, events, mismatch=False):
    accounts = {}
    for arm in ('baseline', 'buyer'):
        own = [e for e in events if e.get('arm') == arm and e.get('phase') == PHASE]
        entries = sum(e['event']=='entry' for e in own)
        closed = sum(e['event']=='exit' for e in own)
        unresolved = sum(e['event']=='unresolved' for e in own)
        accounts[arm] = dict(entries=entries, closed=closed, unresolved=unresolved,
                             open=entries-closed-unresolved, realizedNetUsdc=sum(
                             e['netRaw']/1e6 for e in own if e['event']=='exit'))
    if mismatch:
        accounts['baseline']['realizedNetUsdc'] = 77
    with ZipFile(path, 'w') as z:
        z.writestr('liquidity-study.jsonl', '\n'.join(map(json.dumps, events)))
        z.writestr('liquidity-summary.json', json.dumps(dict(mode='paper', unit='USDC',
                   selected=1, afterFiveMinutes=dict(accounts=accounts))))


class ImpactTest(unittest.TestCase):
    def test_only_clean_closed_rejections_count_as_avoided_or_missed(self):
        rows = [assess(MINT, journal(s,n,state)) for s,n,state in [
            ('reject',-3_000_000,'closed'),('reject',2_000_000,'closed'),
            ('pass',4_000_000,'closed'),('unknown',-8_000_000,'closed'),
            ('reject',0,'noRoute'),('reject',0,'open'),('reject',0,'unresolved')]]
        m = metrics(rows)
        self.assertEqual(m['unknownEvidenceReasons'], {'fixture': 1})
        self.assertEqual(metrics([])['unknownEvidenceReasons'], {})
        self.assertEqual((m['executableControls'],m['cleanClosedPairs']), (6,3))
        self.assertEqual((m['avoidedLossUsdc'],m['missedGainUsdc'],m['realizedFilterImpactUsdc']),
                         (3,2,1))
        self.assertEqual(rows[3]['controlRealizedUsdc'], -8)
        self.assertTrue(all(r['filterImpactUsdc'] is None for r in rows[3:]))
        self.assertIsNone(metrics(rows[3:])['realizedFilterImpactUsdc'])

    def test_noncontemporaneous_and_inconsistent_pass_never_enter_totals(self):
        for index, key, wrong in [(0,'assessedAt',1299),(2,'at',1304),(2,'qty',101),
                                  (4,'reason','time'), (3,'creditRaw',1)]:
            with self.subTest(key=key):
                events = journal('pass')
                events[index][key] = wrong
                with self.assertRaises(ValueError):
                    assess(MINT, events)

    def test_summary_reconciliation_and_legacy_inputs(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/'run.zip'
            data = journal()+[dict(event='exit', phase='discovery', arm='baseline', mint=MINT)]
            archive(p, data)
            self.assertEqual(read_cohort(p)['rows'][0]['filterImpactUsdc'],3)
            archive(p,data,mismatch=True)
            with self.assertRaisesRegex(ValueError,'accountPnlMismatch'):
                read_cohort(p)
            with ZipFile(p,'w') as z:
                z.writestr('liquidity-summary.json','{}')
            self.assertEqual(read_cohort(p)['status'],'beforeMatureComparison')

    def test_mint_repeated_after_unknown_not_selected_retroactively(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            sources = []
            for run, attempt, status in [(22,2,'reject'),(12,1,'unknown')]:
                name = f'{run}-{attempt}.zip'
                archive(root/name,journal(status))
                sources.append(dict(runId=run,attempt=attempt,input=name,createdAt=str(run)))
            (root/'sources.json').write_text(json.dumps(sources))
            r = report(root)
            self.assertEqual((r['repeatMintExposures'],r['allCohortExposures']['cleanClosedPairs']),
                             (1,1))
            self.assertIsNone(r['firstVerifiedExposurePerMint']['realizedFilterImpactUsdc'])
            (root/'sources.json').write_text(json.dumps(sources+sources[:1]))
            with self.assertRaisesRegex(ValueError,'duplicateSourceRun'):
                report(root)
