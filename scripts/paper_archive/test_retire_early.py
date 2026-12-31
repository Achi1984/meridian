import gzip
import subprocess
import sys
import tempfile
import textwrap
from contextlib import ExitStack
import unittest
from pathlib import Path
from unittest.mock import patch
import retire_early as e

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO/'scripts/research'))
import top100_runner_paper as runner
WORKFLOW = (REPO/'.github/workflows/top100-runner-paper.yml').read_text()


class TestEarly(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for k in e.PAIR:
            (self.root/k).write_bytes(b'{}')
        self.receipt = dict(bot=e.BOT, status='stopped', source='a'*40, archive='b'*40,
                            manifest='c'*64, files={k:e.digest(b'{}') for k in e.PAIR})

    def test_only_exact_frozen_pair(self):
        e.unchanged(self.root, self.receipt)
        for k in e.PAIR:
            (self.root/k).write_bytes(b'{"changed":true}')
            with self.assertRaises(ValueError):
                e.unchanged(self.root, self.receipt)
            (self.root/k).write_bytes(b'{}')
        with self.assertRaises(ValueError):
            e.unchanged(self.root, dict(self.receipt, bot='other'))

    def test_restart_no_new_snapshot(self):
        self.make_receipt()
        (self.root/e.MARKER).write_bytes(e.encode(self.receipt))
        with patch.object(e, 'verify', return_value=('c'*64, [])), patch.object(e, 'prepare') as build:
            e.freeze(self.root, self.root)
            build.assert_not_called()
        with patch.object(e, 'verify', return_value=('d'*64, [])):
            with self.assertRaises(ValueError):
                e.freeze(self.root, self.root)

    def test_readback_failure_does_not_stop(self):
        with patch.object(e,'git',return_value=b'a'*40), patch.object(e,'prepare',return_value=({'x':b'x'},dict(bot=e.BOT,schema=1,gaps=[]))), patch.object(e,'persist',return_value='b'*40), patch.object(e,'reread',side_effect=ValueError('failed')):
            with self.assertRaisesRegex(ValueError, 'failed'):
                e.freeze(self.root, self.root)
        self.assertFalse((self.root/e.MARKER).exists())

    def make_receipt(self):
        path = self.root/e.BASE/'final'/self.receipt['source']
        path.mkdir(parents=True)
        for k in e.PAIR:
            (path/(k+'.gz')).write_bytes(gzip.compress(b'{}'))
        (self.root/e.STOP).write_bytes(e.encode(self.receipt))

    def test_lost_dashboard_marker_is_restored_only_from_verified_archive(self):
        self.make_receipt()
        marker = self.root/e.MARKER
        with patch.object(e, 'verify', return_value=('c'*64, [])), patch.object(e, 'prepare') as build:
            self.assertFalse(e.freeze(self.root, self.root))
            self.assertEqual(marker.read_bytes(), e.encode(self.receipt))
            marker.unlink()
            (self.root/e.PAIR[0]).write_bytes(b'{"changed":true}')
            with self.assertRaisesRegex(ValueError, 'frozen data changed'):
                e.freeze(self.root, self.root)
            self.assertFalse(marker.exists())
            build.assert_not_called()

    def test_conflicting_or_missing_archive_receipt_never_resumes(self):
        self.make_receipt()
        (self.root/e.MARKER).write_bytes(b'{}')
        with patch.object(e, 'verify', return_value=('c'*64, [])):
            with self.assertRaisesRegex(ValueError, 'disagree'):
                e.freeze(self.root, self.root)
        (self.root/e.STOP).unlink()
        with self.assertRaisesRegex(ValueError, 'isolated receipt missing'):
            e.freeze(self.root, self.root)

    def test_ineligible_is_normal_continuation_without_receipt(self):
        source = 'e'*40
        row = dict(sourceRevision=source)
        report = dict(latestScan=row, protocol='top100-acceleration-v1', asOf=5, portfolio={})
        ledger = dict(account=dict(asOf=5, positions={}, closed=[{}]*30))
        for name, value in [(e.PAIR[0], report), (e.PAIR[1], ledger),
                            ('top100-runner-paper.json', row), ('top100-runner-audit.json', row),
                            ('top100-runner-breadth.json', dict(row, breadthDecisions={}))]:
            (self.root/name).write_bytes(e.encode(value))
        for realized, net, n in [(1, '-1', 30), (-1, '0', 30), (-1, '-1', 29)]:
            result = ([], [{}]*n, dict(realizedUSDT=realized, netUSDT=net))
            with patch.object(e, 'reconcile', return_value=result), patch.object(e, 'git', return_value=b'a'*40):
                self.assertIsNone(e.prepare(self.root, source, source))
                self.assertTrue(e.freeze(self.root, self.root))
                self.assertFalse((self.root/e.STOP).exists())
                self.assertFalse((self.root/e.MARKER).exists())

    def test_after_archive_outage_wait_for_fresh_joint_observation(self):
        old = 'a'*40
        latest = dict(sourceRevision='b'*40, asOf=8)
        report = dict(latestScan=dict(sourceRevision=old), protocol='top100-acceleration-v1', asOf=5)
        (self.root/e.PAIR[0]).write_bytes(e.encode(report))
        (self.root/e.PAIR[1]).write_bytes(e.encode(dict(account=dict(asOf=5))))
        for k in ('paper', 'audit', 'breadth'):
            (self.root/('top100-runner-'+k+'.json')).write_bytes(e.encode(latest))
        with patch.object(e, 'git', return_value=b'a'*40):
            self.assertTrue(e.freeze(self.root, self.root))
        self.assertFalse((self.root/e.STOP).exists())
        self.assertFalse((self.root/e.MARKER).exists())

    def test_runner_skips_early_when_marked_or_not_authorized(self):
        (self.root/'spot-discovery-state.json.gz').write_bytes(gzip.compress(
            e.encode(dict(archives=[], state=dict(observations=dict(series=[]))))))
        (self.root/'spot-discovery.json').write_bytes(b'{}')
        (self.root/'top100-runner-paper.json').write_bytes(e.encode(dict(asOf=5)))
        with ExitStack() as stack:
            for fn in ('advance', 'update_shadow', 'update_retry', 'update_coverage'):
                stack.enter_context(patch.object(runner, fn))
            early = stack.enter_context(patch.object(runner, 'update_early', side_effect=RuntimeError('early')))
            stack.enter_context(patch.object(runner, 'track_capacity', side_effect=RuntimeError('capacity')))
            for allow, marked, reached in [(False, False, 'capacity'), (True, False, 'early'), (True, True, 'capacity')]:
                if marked:
                    (self.root/e.MARKER).write_bytes(e.encode(self.receipt))
                with self.assertRaisesRegex(RuntimeError, reached):
                    runner.main(self.root, 'a'*40, allow_early=allow)
            early.assert_called_once()

    def test_writer_order_and_scoped_credentials(self):
        labels = ('concurrency: top100-runner-paper', 'id: earlyvault', 'id: early\n',
                  'id: observe', 'Publish paper journal', 'Report incomplete Early archive')
        offsets = [WORKFLOW.index(k) for k in labels]
        self.assertEqual(offsets, sorted(offsets))
        self.assertIn('persist-credentials: false', WORKFLOW[offsets[1]:offsets[2]])
        self.assertIn("steps.earlyvault.outcome == 'success'", WORKFLOW[offsets[2]:offsets[3]])
        self.assertNotIn('EARLY_TOKEN', WORKFLOW[offsets[3]:])
        self.assertIn("steps.earlyvault.outcome != 'success'", WORKFLOW[offsets[-1]:])
        self.assertIn("discover -v -s scripts/paper_archive -p 'test_retire_early.py'", WORKFLOW)

    def test_failed_earlyvault_keeps_other_observations_without_restart(self):
        # Exercise the actual shell guard, including a stale true output.
        script = WORKFLOW.split('id: observe\n', 1)[1].split('run: |\n', 1)[1]
        script = textwrap.dedent(script.split('          python scripts/research/', 1)[0])
        for vault, step, active, expected in [('failure', 'skipped', '', False),
                                              ('failure', 'success', 'true', False),
                                              ('success', 'failure', 'true', False),
                                              ('success', 'success', 'false', False),
                                              ('success', 'success', 'true', True)]:
            flags = subprocess.check_output(['bash', '-c', script + 'echo "${flag[@]}"'],
                cwd=self.root, text=True, env=dict(VAULT='failure', GITHUB_OUTPUT=str(self.root/'out'),
                    EARLY_VAULT=vault, EARLY_CHECK=step, EARLY_ACTIVE=active)).split()
            self.assertIn('--skip-stable', flags)
            self.assertEqual('--allow-early' in flags, expected)
