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
