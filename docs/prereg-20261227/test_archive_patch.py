from pathlib import Path
import tempfile
import json
import unittest
import archive_patch as arch


class Patch(unittest.TestCase):
    def test_complete_grid(self):
        arch.grid(60000,60000,3,[180000,120000,60000])
        for bad in ([60000,120000],[60000,60000,180000],[60000,120000,240000]):
            with self.assertRaises(ValueError):
                arch.grid(60000,60000,3,bad)

    def test_end_exclusive(self):
        arch.grid(arch.BOUND-60000,60000,1,[arch.BOUND-60000])
        with self.assertRaises(ValueError):
            arch.grid(arch.BOUND,60000,1,[arch.BOUND])

    def test_provider_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'metrics-2022-05-04.zip'
            p.write_bytes(b'wrong')
            arch.sidecar(p).write_text(arch.digest(p)+'  ALGOUSDT-'+p.name)
            with self.assertRaisesRegex(ValueError,'provider mismatch'):
                arch.inspect(p)

    def test_evidence(self):
        data=json.loads((arch.HERE/'archive_summary.json').read_text())
        self.assertEqual((data['prior'],data['total']),(arch.PRIOR,577))
        self.assertEqual(len(set(x['source'] for x in data['added'])),9)
        self.assertEqual(sum(x['rows'] for x in data['added']),18528)
        for x in data['added']:
            name,pin,url=arch.proof(Path(x['source']).name)
            self.assertEqual((pin,url),(x['sha256'],x['checksum_url']))
            self.assertEqual(x['gaps'],0)
            self.assertLess(x['last_ms'],arch.BOUND)

    def test_bad_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp)/arch.MANIFEST).write_text('{}')
            with self.assertRaisesRegex(ValueError,'manifest'):
                arch.validate(Path(tmp),arch.PRIOR)

    def test_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,'fresh target'):
                arch.build(Path(tmp),Path(tmp),Path(tmp))
