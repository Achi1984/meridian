import unittest
from retire import eligible


class StopTests(unittest.TestCase):
    def test_require_both_accounts_and_complete_loss_evidence(self):
        bad = dict(closed=30, realizedUSDT=-1, profitFactor=.99)
        self.assertTrue(eligible(dict(baseline=bad, excludeUsdStablecoins=bad)))
        self.assertFalse(eligible(dict(baseline=bad)))
        for updates in [dict(closed=29),dict(realizedUSDT=0,profitFactor=1),dict(realizedUSDT=1,profitFactor=None)]:
            self.assertFalse(eligible(dict(baseline=bad, excludeUsdStablecoins=bad | updates)))

    def test_receipt_requires_same_publication_and_memory(self):
        from tempfile import TemporaryDirectory
        from retire import verify_receipt, Path, PAIR, STABLE, PREFIX, encode, digest
        with TemporaryDirectory() as work:
            folder = Path(work)
            (folder/PREFIX).mkdir(parents=True)
            for name in PAIR:
                (folder/name).write_bytes(b'{}')
            marker = folder/PREFIX/'stopped.json'
            row = dict(status='stopped',bot=STABLE,report_sha256=digest(b'{}'),state_sha256=digest(b'{}'),
                       manifest_sha256='1'*64,archive_commit='a'*40,path=str(PREFIX/'snapshots'/('b'*40)))
            marker.write_bytes(encode(row))
            self.assertEqual(verify_receipt(folder,folder),row)
            for name in PAIR:
                (folder/name).write_bytes(b'changed')
                with self.assertRaises(ValueError):
                    verify_receipt(folder,folder)
                (folder/name).write_bytes(b'{}')
            marker.write_bytes(encode(row | dict(bot='unknown')))
            with self.assertRaises(ValueError):
                verify_receipt(folder,folder)

    def test_supplements_do_not_starve_later_artifacts(self):
        import supplement as s
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as work:
            vault = s.Path(work)
            root = vault/s.ROOT/s.SCALP
            (root/'core').mkdir(parents=True)
            (root/'core/manifest.json').write_bytes(b'{}')
            batch = root/'supplements/batch-0'
            batch.mkdir(parents=True)
            (batch/'1.zip').write_bytes(b'already saved')
            (batch/'rejected.json').write_bytes(b'[2]')
            items = {n: dict(id=n, expired=False) for n in range(1,4)}
            with patch.object(s,'verify'), patch.object(s,'inventory',return_value=items), \
                 patch.object(s,'api',return_value=b'zip') as api, patch.object(s,'valid_artifact'), \
                 patch.object(s,'append') as append, patch.dict(s.os.environ,GITHUB_RUN_ID='1',GITHUB_RUN_ATTEMPT='1'):
                self.assertEqual(s.save(vault,s.SCALP,1), (False,0))
                api.assert_called_once_with('artifacts/3/zip')
                self.assertIn('3.zip',append.call_args.args[3])
