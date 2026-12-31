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
