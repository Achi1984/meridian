"""Synthetic UTC cutover. No exchange or real account data."""
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import patch
import lab


def day(start):
    bars = [dict(time=t, open=100, high=101, low=99, close=100, volume=10)
            for t in range(start, start+lab.DAY, lab.BAR)]
    return bars, {t: 0.0 for t in range(start, start+lab.DAY, lab.STEP)}


class Scope(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.now = datetime(2027, 1, 2, 1, 17, tzinfo=timezone.utc)
        self.end = int(self.now.timestamp())*1000//lab.DAY*lab.DAY
        for name in ('history', 'experiment', 'additions', 'measure', 'scan', 'utc_now'):
            mock = patch.object(lab, name)
            setattr(self, name, mock.start())
            self.addCleanup(mock.stop)
        self.scan.return_value = dict(ranked=0)
        self.utc_now.return_value = self.now
        self.history.return_value = day(self.end-lab.DAY)
        for file in ('report.json', 'history.json', 'trials.jsonl'):
            (self.root/file).write_text('historical')

    def seed(self):
        start = self.end - 2*lab.DAY
        rev, digest = lab.frozen_hashes()
        base = lab.extend({}, *day(start-2*lab.DAY), rev, lab.COST)
        base = lab.extend(base, *day(start), rev, lab.COST)
        cohort = lab.observe({}, base, digest, lab.COST, start)
        for file, value in [('forward.json', base), ('challengers.json', cohort)]:
            (self.root/file).write_text(lab.encode(value))

    def invoke(self, nightly=False):
        lab.main(self.root/'empty', self.root, nightly)
        for mock in (self.experiment, self.additions, self.measure):
            mock.assert_not_called()
        for file in ('report.json', 'history.json', 'trials.jsonl'):
            self.assertEqual((self.root/file).read_text(), 'historical')
        return lab.read(self.root/'operations.json', {})['status']

    def test_existing_only_and_repeat(self):
        self.seed()
        self.assertEqual(self.invoke(), 'current')
        self.assertEqual(self.invoke(True), 'current')
        self.history.assert_called_once_with(self.end-lab.DAY, self.end)
        for file in ('forward.json','challengers.json'):
            self.assertEqual(lab.read(self.root/file, {})['until'], self.end)

    def test_missing(self):
        self.assertEqual(self.invoke(True), 'blocked')
        self.history.assert_not_called()
        self.assertFalse((self.root/'forward.json').exists())

    def test_changed_rules_and_stop(self):
        self.seed()
        with patch('lab.frozen_hashes', return_value=('other', 'other')):
            self.assertEqual(self.invoke(), 'blocked')
        (self.root/'STOP').touch()
        self.assertEqual(self.invoke(True), 'STOP')
        self.history.assert_not_called()

    def test_failed_challenger_cannot_advance_baseline(self):
        self.seed()
        original = (self.root/'forward.json').read_bytes()
        with patch('lab.observe', side_effect=ValueError('drift')):
            self.assertEqual(self.invoke(), 'blocked')
        self.assertEqual((self.root/'forward.json').read_bytes(), original)

    def test_overlap_and_midnight(self):
        self.utc_now.side_effect = [lab.LOCK-timedelta(seconds=1), lab.LOCK]
        self.assertEqual(self.invoke(True), 'blocked')
        self.utc_now.side_effect = None
        self.utc_now.return_value = datetime(2027,1,1,tzinfo=timezone.utc)
        self.assertEqual(self.invoke(), 'waiting')
        self.assertEqual(self.invoke(True), 'blocked')
        self.history.assert_not_called()

    def test_second_write_failure_aborts_job(self):
        self.seed()
        write = Path.write_text

        def fail_second(path, payload):
            if path.name == 'challengers.json':
                raise OSError('disk full')
            return write(path, payload)

        with patch.object(Path, 'write_text', fail_second), self.assertRaises(OSError):
            lab.main(self.root/'empty', self.root, True)
        self.assertFalse((self.root/'operations.json').exists())
