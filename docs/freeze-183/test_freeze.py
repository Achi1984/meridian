from pathlib import Path
import tempfile
import shutil
import unittest
import verify

class Freeze(unittest.TestCase):
    def test_metadata(self):
        for name,digest in verify.PINS.items():
            raw=verify.read(verify.HERE/name,digest)
            with self.subTest(name=name), tempfile.TemporaryDirectory() as d:
                p=Path(d)/name
                p.write_bytes(raw+b' ')
                with self.assertRaises(ValueError): verify.read(p,digest)

    def test_no_override(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for name in verify.PINS:shutil.copy(verify.HERE/name,root)
            for key,replacement in [(b'LOCKED',b'OPEN'),(b'false',b'true'),(b'183',b'184')]:
                p=root/'freeze.json'
                p.write_bytes((verify.HERE/p.name).read_bytes().replace(key,replacement))
                with self.assertRaisesRegex(ValueError,'freeze.json'):verify.check(root,root)

    def test_bad_source(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            first=(verify.HERE/'source_files.sha256').read_text().splitlines()[0].split()[1]
            for content in [None,b'changed']:
                if content:(root/first).write_bytes(content)
                with self.assertRaisesRegex(ValueError,first):verify.check(verify.HERE,root)
