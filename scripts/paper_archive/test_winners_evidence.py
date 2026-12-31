import gzip
import io
import unittest
import zipfile
from archive import digest, encode
from winners_evidence import validate_zip


class WinnersEvidence(unittest.TestCase):
    def make(self, patch=None):
        data = encode(dict(source='independent_shadow'))
        engine = dict(live=False, version='V12.103', mode='maker', role='paper', minutes=480,
                      initial=5000, realized=0, observed_until=100, positions={}, pending={},
                      cash=5000, free=5000, equity=5000, net=0, closed=0)
        files = {'base':'a'*40, 'Dashboard.md':'# Public', 'maker136-evidence.json.gz':gzip.compress(data),
                 'maker136.json':encode(dict(engine=engine, source='independent_shadow',
                                             version='V12.136', evidence_sha256=digest(data))),
                 'portfolio.json':encode(dict(version='V12.145')),
                 'report.json':encode(dict(mode='read_only_paper_snapshot'))}
        files.update(patch or {})
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w') as z:
            for name, value in files.items():
                z.writestr(name, value)
        raw = buf.getvalue()
        return raw, 'sha256:' + digest(raw)

    def test_digest_and_binding(self):
        raw, expected = self.make()
        self.assertEqual(validate_zip(raw, expected)['closed'], 0)
        with self.assertRaises(ValueError):
            validate_zip(raw, 'sha256:'+'1'*64)
        for patch in [{'base':'main'}, {'other':'data'}, {'report.json':'{"mode":"other"}'},
                      {'maker136-evidence.json.gz':gzip.compress(b'{}')},
                      {'Dashboard.md':'{"api_key":"forbidden"}'}]:
            with self.assertRaises(ValueError):
                validate_zip(*self.make(patch))
