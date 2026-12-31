"""Isolated synthetic tests. No network, no real archive, no workflow."""
import copy
import gzip
import sys
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
import retire_selective as r

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO/'scripts/research'))
import top100_runner_paper as runner

SRC = 'e'*40


def sources(extra=None):
    ledger = dict(startedAt=1, asOf=5, cashUSDT='1000', feeBpsPerSide='20', positions={}, closed=[], decisions={})
    paper = dict(ledger, sourceRevision=SRC, runnerCoverage={'n': 1})
    audit = dict(sourceRevision=SRC, asOf=5, portfolio=dict(complete=True))
    arms = {a: dict(ledger, asOf=7) for a in ('original', 'noUsdPegs', 'noUsdPegsAndBreadth')}
    summary = {a: dict(closed=0, open=0) for a in arms}
    breadth = dict(sourceRevision=SRC, asOf=7, accounts=arms, summary=summary, breadthDecisions={})
    return dict(zip(r.SOURCES, [r.encode(x) for x in (paper, audit, breadth)]))


class Selective(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.raw = sources()
        for name, data in self.raw.items():
            (self.root/name).write_bytes(data)

    def receipt(self, key):
        return dict(bot=r.bot(key), status='stopped', source=SRC, archive='b'*40, manifest='c'*64,
                    files=r.frozen(self.raw, key))

    def vault_receipt(self, key):
        receipt = self.receipt(key)
        snap = self.root/r.base(key)/'final'/SRC
        snap.mkdir(parents=True)
        for name, data in self.raw.items():
            (snap/(name+'.gz')).write_bytes(gzip.compress(data))
        (self.root/r.stop(key)).write_bytes(r.encode(receipt))
        return receipt

    def test_owned_ledger_ignores_other_arms_collector_and_coverage(self):
        base = {k: r.frozen(self.raw, k) for k in r.KEYS}
        breadth = r.load(self.raw[r.SOURCES[2]])
        breadth['accounts']['noUsdPegsAndBreadth']['closed'] = [{'x': 1}]
        breadth['sourceRevision'] = 'f'*40
        paper = r.load(self.raw[r.SOURCES[0]])
        paper['runnerCoverage'] = {'n': 2}
        moved = dict(self.raw, **{r.SOURCES[2]: r.encode(breadth), r.SOURCES[0]: r.encode(paper)})
        self.assertEqual(base, {k: r.frozen(moved, k) for k in r.KEYS})
        breadth['accounts']['original']['cashUSDT'] = '1'
        moved[r.SOURCES[2]] = r.encode(breadth)
        self.assertNotEqual(base['breadth-original'], r.frozen(moved, 'breadth-original'))
        self.assertEqual(base['breadth-no-usd-pegs'], r.frozen(moved, 'breadth-no-usd-pegs'))

    def test_each_bot_decides_alone(self):
        outcomes = dict(paper=True, **{'breadth-original': ValueError('unclear'), 'breadth-no-usd-pegs': False})
        def fake(folder, vault, key):
            if isinstance(outcomes[key], Exception):
                raise outcomes[key]
            return outcomes[key]
        with patch.object(r, 'freeze', side_effect=fake):
            self.assertEqual(r.run(self.root, self.root), (['paper'], ['breadth-original']))

    def test_ineligible_continues_without_receipt(self):
        row = dict(realizedUSDT=-1, netUSDT='-1')
        cases = [(30, 1, '-1'), (30, -1, '0'), (29, -1, '-1')]
        for key in r.KEYS:
            for n, realized, net in cases:
                result = ([], [{}]*n, dict(row, realizedUSDT=realized, netUSDT=net))
                with patch.object(r, 'reconcile', return_value=result), patch.object(r, 'git', return_value=b'a'*40):
                    self.assertIsNone(r.prepare(self.root, key, SRC, SRC))
                    self.assertFalse(r.freeze(self.root, self.root, key))
                self.assertFalse((self.root/r.stop(key)).exists())
                self.assertFalse((self.root/r.marker(key)).exists())

    def test_missing_later_exit_quote_or_broken_journal_keeps_observing(self):
        breadth = r.load(self.raw[r.SOURCES[2]])
        breadth['accounts']['original']['positions'] = {'X-USDT': {'entryAt': 1}}
        (self.root/r.SOURCES[2]).write_bytes(r.encode(breadth))
        self.assertIsNone(r.prepare(self.root, 'breadth-original', SRC, SRC))
        with patch.object(r, 'reconcile', side_effect=ValueError('inconsistent')):
            self.assertIsNone(r.prepare(self.root, 'breadth-no-usd-pegs', SRC, SRC))

    def test_incomplete_archive_or_readback_failure_does_not_stop(self):
        ok = ({'x': b'x'}, dict(bot='b', schema=1, gaps=[]), {})
        for key in r.KEYS:
            with patch.object(r, 'git', return_value=b'a'*40), patch.object(r, 'prepare', return_value=ok), \
                    patch.object(r, 'create', return_value=('c'*64, ['missing evidence'])):
                with self.assertRaisesRegex(ValueError, 'incomplete archive'):
                    r.freeze(self.root, self.root, key)
            with patch.object(r, 'git', return_value=b'a'*40), patch.object(r, 'prepare', return_value=ok), \
                    patch.object(r, 'create', return_value=('c'*64, [])), \
                    patch.object(r, 'persist', return_value='b'*40), patch.object(r, 'reread', side_effect=ValueError('failed')):
                with self.assertRaisesRegex(ValueError, 'failed'):
                    r.freeze(self.root, self.root, key)
            self.assertFalse((self.root/r.stop(key)).exists() or (self.root/r.marker(key)).exists())
        with patch.object(r, 'freeze', side_effect=ValueError('failed')):
            self.assertEqual(r.run(self.root, self.root, ('paper',)), ([], ['paper']))

    def test_restart_restores_marker_only_from_verified_archive(self):
        for key in r.KEYS:
            receipt = self.vault_receipt(key)
            marker = self.root/r.marker(key)
            with patch.object(r, 'verify', return_value=('c'*64, [])), patch.object(r, 'prepare') as build:
                self.assertTrue(r.freeze(self.root, self.root, key))
                self.assertEqual(marker.read_bytes(), r.encode(receipt))
                marker.write_bytes(b'{}')
                with self.assertRaisesRegex(ValueError, 'disagree'):
                    r.freeze(self.root, self.root, key)
                marker.unlink()
                build.assert_not_called()
            with patch.object(r, 'verify', return_value=('d'*64, [])):
                with self.assertRaisesRegex(ValueError, 'cannot confirm'):
                    r.freeze(self.root, self.root, key)
            (self.root/r.stop(key)).unlink()
            with self.assertRaisesRegex(ValueError, 'isolated receipt missing'):
                marker.write_bytes(b'{}')
                r.freeze(self.root, self.root, key)
            marker.unlink()

    def test_changed_frozen_ledger_is_never_confirmed(self):
        self.vault_receipt('breadth-original')
        breadth = r.load(self.raw[r.SOURCES[2]])
        breadth['accounts']['original']['cashUSDT'] = '999'
        (self.root/r.SOURCES[2]).write_bytes(r.encode(breadth))
        with patch.object(r, 'verify', return_value=('c'*64, [])):
            with self.assertRaisesRegex(ValueError, 'frozen data changed'):
                r.freeze(self.root, self.root, 'breadth-original')
        self.assertFalse((self.root/r.marker('breadth-original')).exists())
        # The other arm's receipt is independent of that change.
        self.vault_receipt('breadth-no-usd-pegs')
        with patch.object(r, 'verify', return_value=('c'*64, [])):
            self.assertTrue(r.freeze(self.root, self.root, 'breadth-no-usd-pegs'))


class RunnerLocks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root/'spot-discovery-state.json.gz').write_bytes(gzip.compress(
            r.encode(dict(archives=[], state=dict(observations=dict(series=[]))))))
        (self.root/'spot-discovery.json').write_bytes(b'{}')
        self.paper = r.encode(dict(asOf=5, runnerCoverage={}))
        (self.root/'top100-runner-paper.json').write_bytes(self.paper)

    def run_main(self, audit=False, **kwargs):
        calls = []
        with ExitStack() as stack:
            for fn in ('advance', 'update_shadow', 'update_retry', 'update_early', 'track_capacity', 'update_breadth'):
                stack.enter_context(patch.object(runner, fn, side_effect=lambda *a, _n=fn, **k: calls.append((_n, k))))
            stack.enter_context(patch.object(runner, 'update_coverage', return_value={}))
            stack.enter_context(patch.object(runner, 'build_report', side_effect=None if audit else AssertionError('audit rewritten')))
            try:
                runner.main(self.root, 'a'*40, skip_stable=True, **kwargs)
            except AssertionError:
                raise
            except (KeyError, TypeError):
                pass
        return calls

    def test_retired_runner_is_not_advanced_or_rewritten_but_collector_side_runs(self):
        names = [n for n, _ in self.run_main(retired=frozenset({'paper'}))]
        self.assertNotIn('advance', names)
        self.assertNotIn('update_shadow', names)
        self.assertIn('track_capacity', names)
        self.assertEqual((self.root/'top100-runner-paper.json').read_bytes(), self.paper)

    def test_marker_alone_locks_one_arm_only(self):
        (self.root/'top100-runner-breadth-original-retired.json').write_bytes(b'{}')
        self.assertTrue(runner.parked(self.root, frozenset(), 'breadth-original'))
        self.assertFalse(runner.parked(self.root, frozenset(), 'breadth-no-usd-pegs'))
        self.assertFalse(runner.parked(self.root, frozenset(), 'paper'))
        names = [n for n, _ in self.run_main(audit=True)]
        self.assertIn('advance', names)

    def test_breadth_receives_only_the_retired_arms(self):
        calls = self.run_main(audit=True, retired=frozenset({'breadth-no-usd-pegs'}))
        self.assertEqual([k['retired'] for n, k in calls if n == 'update_breadth'], [('noUsdPegs',)])


if __name__ == '__main__':
    unittest.main()
