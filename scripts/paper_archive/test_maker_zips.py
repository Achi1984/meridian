import io
import unittest
import zipfile
from unittest.mock import patch

from archive import digest, encode
import maker_zips as m


class MakerZip(unittest.TestCase):
    def package(self, **overrides):
        state = dict(live=False, version='V12.103', mode='maker', role='paper', minutes=480,
                     initial=5000, realized=0, observed_until=100, positions={}, pending={},
                     cash=5000, free=5000, equity=5000, net=0)
        files = {'state.json': encode(state), 'previous': 'a' * 40, 'events.json': '[]',
                 'depth.json': '{}', 'Dashboard.md': '# Test'}
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w') as z:
            for name, value in {**files, **overrides}.items():
                if value is not None:
                    z.writestr(name, value)
        raw = buf.getvalue()
        return dict(workflow=m.WORKFLOW, name=m.NAME, digest='sha256:' + digest(raw)), raw

    def test_exact_public_snapshot(self):
        with patch.dict(m.ARTIFACTS, {m.MAKER: m.SPEC}):
            meta, raw = self.package()
            m.validate(meta, raw)
            with self.assertRaises(ValueError):
                m.validate(meta, raw + b'X')
            for invalid in [{'unknown.json': '{}'}, {'events.json': None}, {'events.json': '{}'},
                            {'depth.json': '{"apiKey":"test"}'}, {'previous': 'main'}]:
                with self.assertRaises(ValueError):
                    m.validate(*self.package(**invalid))


    def test_bad_snapshot_fields(self):
        for key in ('positions', 'pending'):
            with self.assertRaises(ValueError):
                m.validate_state({key: [], ('positions' if key == 'pending' else 'pending'): {}})

    def test_resume_after_rejection(self):
        from pathlib import Path
        import tempfile
        with tempfile.TemporaryDirectory() as tmp, patch.dict(m.ARTIFACTS,{m.MAKER:m.SPEC}), \
                patch.object(m,'verify'), patch.object(m,'append') as append, \
                patch.object(m,'inventory') as inventory, patch.object(m,'api') as api, \
                patch.dict(m.os.environ, GITHUB_RUN_ID='1', GITHUB_RUN_ATTEMPT='1'):
            root = Path(tmp)/m.ROOT/m.MAKER
            (root/'core').mkdir(parents=True)
            (root/'core/manifest.json').write_bytes(b'{}')
            bad = self.package(**{'events.json':'['*2000+']'*2000})
            good = self.package()
            inventory.return_value = {i:dict(pair[0],id=i,expired=False,created_at='a')
                                      for i,pair in enumerate([bad,good],1)}
            api.side_effect = [bad[1],good[1]]
            with self.assertRaisesRegex(ValueError,'Partial'):
                m.collect(Path(tmp),2)
            files = append.call_args.args[3]
            self.assertEqual(m.load(files['rejected.json']),[1])
            self.assertEqual(files['2.zip'],good[1])
            sub = root/'supplements/maker-zips-1-1'
            sub.mkdir(parents=True)
            for name,data in files.items():
                (sub/name).write_bytes(data)
            with self.assertRaisesRegex(ValueError,'Partial'):
                m.collect(Path(tmp),2)
            self.assertEqual(api.call_count,2)
            append.assert_called_once()
