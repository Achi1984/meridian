import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import retire_early as e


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
