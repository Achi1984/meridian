import importlib.util
import pathlib
import unittest
from unittest.mock import patch
from io import BytesIO

path=pathlib.Path(__file__).with_name('collect.py')
spec=importlib.util.spec_from_file_location('m13_collect',path)
collector=importlib.util.module_from_spec(spec)
spec.loader.exec_module(collector)

class ReaderTest(unittest.TestCase):
    def test_read_only(self):
        with patch.object(collector,'urlopen',return_value=BytesIO(b'{"accounts":[]}')) as get:
            self.assertEqual(collector.collect('w'),('w',{'accounts':[]}))
            get.assert_called_once_with('https://raw.githubusercontent.com/Achi1984/meridian/v12-winners140/report.json',timeout=45)

    def test_dashboard_text(self):
        with patch.object(collector,'urlopen',return_value=BytesIO(b'# Demo')):
            self.assertEqual(collector.collect('v12-volume176'),('v12-volume176','# Demo'))

    def test_invalid_fails(self):
        with patch.object(collector,'urlopen',return_value=BytesIO(b'broken')):
            with self.assertRaises(ValueError):
                collector.collect('w')

    def test_only_known_sources(self):
        with self.assertRaises(KeyError):
            collector.collect('../other')

if __name__=='__main__': unittest.main()
