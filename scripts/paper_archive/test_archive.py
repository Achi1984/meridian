import io
import tempfile
import unittest
import zipfile
from pathlib import Path

import archive
import evidence
from catalog import GRID, SCALP, STABLE


def fixture():
    entry = dict(eventId='signal', sellBase='1', costUSDT='10', lastExitQuote=dict(
        at=100, bid='9', fullSizeBase='1', netUSDT='8', grossUSDT='9'))
    account = dict(missingValuations=0, cashUSDT='990', positions={'COIN': entry}, decisions={'signal': {}}, closed=[])
    marks = {'COIN': dict(netUSDT='8', quoteAt=100, reason=None)}
    summary = dict(open=1, closed=0, complete=True, marks=marks, netUSDT='-2',
                   liquidationEquityUSDT='998', realizedUSDT='0', missingValuations=0)
    common = dict(asOf=110, sourceRevision='a' * 40, startedAt=50)
    arms = ('baseline', 'excludeUsdStablecoins')
    return (dict(common, accounts=dict.fromkeys(arms, account)),
            dict(common, arms=dict.fromkeys(arms, summary), eligibleEvents=1,
                 paperOnly=True, initialCashUSDT='1000'))


class Snapshot(unittest.TestCase):
    def test_roundtrip_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / GRID
            files = {'source/state.json': b'{}'}
            sha, gaps = archive.create(folder, GRID, files, dict(schema=1, bot=GRID, gaps=[]))
            self.assertEqual(archive.verify(folder, GRID), (sha, gaps))
            self.assertRaises(ValueError, archive.create, folder, GRID, {'a': b'a'}, {})
            (folder / 'source/state.json').write_bytes(b'changed')
            self.assertRaises(ValueError, archive.verify, folder, GRID)

    def test_untracked_files_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / GRID
            archive.create(folder, GRID, {'state.json': b'{}'}, dict(schema=1, bot=GRID, gaps=[]))
            (folder / 'unlisted').write_bytes(b'')
            self.assertRaises(ValueError, archive.verify, folder, GRID)

    def test_corrupt_inputs_rejected(self):
        for raw in (b'{"privateKey":"sample"}', b'{"a":1,"a":2}', b'{"a":NaN}'):
            self.assertRaises(ValueError, archive.load, raw)

    def test_zip_allowlist_and_digest(self):
        raw = archive.encode(dict(asOf=1, phase='planned', accounts={}, bars=0, decisions={}))
        for path, should_pass in [('report.json', True), ('../report.json', False)]:
            out = io.BytesIO()
            with zipfile.ZipFile(out, 'w') as z:
                z.writestr(path, raw)
            data = out.getvalue()
            meta = dict(workflow='btc-grid-paper.yml', name='btc-grid-comparison',
                        digest='sha256:' + archive.digest(data))
            if should_pass:
                archive.valid_artifact(GRID, meta, data)
            else:
                self.assertRaises(ValueError, archive.valid_artifact, GRID, meta, data)
            self.assertRaises(ValueError, archive.valid_artifact, GRID, meta, data + b'X')

    def test_missing_and_expired_artifacts(self):
        item = dict(workflow='btc-scalp-paper.yml', name='btc-scalp-paper',
                    id=1, run_id=2, head_sha='1' * 40, digest=None, expired=False)
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root)
            inv = folder / 'inventory.json'
            inv.write_bytes(archive.encode([item]))
            self.assertRaises(ValueError, archive.artifacts, SCALP, folder, {}, [])
            inv.write_bytes(archive.encode([dict(item, expired=True)]))
            gaps = []
            archive.artifacts(SCALP, folder, {}, gaps)
            self.assertTrue(gaps)
            gaps = []
            archive.artifacts(STABLE, folder, {}, gaps)
            self.assertFalse(gaps)

    def test_stale_mark_rejected(self):
        d, report = fixture()
        positions, metrics = evidence.stable(d, report)
        self.assertEqual(positions[0]['netPnlUSDT'], '-2')
        self.assertEqual(len(positions), 2)
        d['asOf'] = report['asOf'] = 60101
        self.assertRaises(ValueError, evidence.stable, d, report)

    def test_cohort_mismatch(self):
        d, report = fixture()
        report['sourceRevision'] = 'f' * 40
        self.assertRaises(ValueError, evidence.stable, d, report)

    def test_trade_overlap_gap_and_revision(self):
        trade = dict(at=0, exitBar=1, side=1, entry=5, exit=4, pnl=-1)
        first = dict(trades=[trade], closed=1, start=0)
        final = dict(trades=[dict(trade, at=3)], closed=2, start=0, balance=998, phase='archived')
        tx, m = evidence.scalp([first, final], final)
        self.assertEqual((len(tx), m['realizedUSDT']), (2, -2))
        self.assertRaises(ValueError, evidence.scalp, [final], final)
        self.assertRaises(ValueError, evidence.scalp,
                          [first, dict(first, trades=[dict(trade, exit=3)]), final], final)

    def test_no_false_flat_v12(self):
        d = dict(live=False, positions={'x': {}}, closed=0, net=0)
        self.assertRaises(ValueError, evidence.reversal, d, [])

    def test_grid_mark(self):
        arms = ('fixed', 'adaptive', 'model')
        a = dict(cash=90, btc=2, equity=110, fills=3, cycles=1)
        d = dict(accountStates=dict.fromkeys(arms, a), phase='manage_only', lastClose=10)
        positions, _ = evidence.grid(d)
        self.assertEqual(positions[0]['markUSDT'], 10)
        d['accountStates']['model'] = dict(a, btc=1)
        self.assertRaises(ValueError, evidence.grid, d)


if __name__ == '__main__':
    unittest.main()
