"""Synthetische Tests für check.py. Keine echten Daten, kein Netzwerk."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check  # noqa: E402


def _bars(n=None):
    n = n if n is not None else (check.END_MS - check.START_MS) // check.BAR_STEP_MS
    return [{"time": check.START_MS + i * check.BAR_STEP_MS, "open": 1.0, "high": 2.0,
             "low": 0.5, "close": 1.5, "volume": 10} for i in range(n)]


def _rates():
    return {str(check.START_MS + i * check.FUNDING_STEP_MS): 0.0001 for i in range(3)}


class CheckTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self._orig = check.MANIFEST_SHA256
        self.addCleanup(setattr, check, "MANIFEST_SHA256", self._orig)
        self.bars, self.rates = _bars(), _rates()
        self.entries = {}
        for rel in check.DATA_FILES:
            self.write(rel, {"bars": self.bars, "rates": self.rates})

    def write(self, rel, obj):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        data = json.dumps(obj).encode()
        p.write_bytes(data)
        self.entries[rel] = {"source": rel, "extract_sha256": hashlib.sha256(data).hexdigest(),
                             "last_ms": check.END_MS - check.BAR_STEP_MS}

    def finish(self, entries=None, count=check.EXPECTED_FILES, patch=None):
        entries = dict(self.entries) if entries is None else entries
        i = 0
        while len(entries) < count:
            rel = f"filler/{i}.txt"
            (self.root / "filler").mkdir(exist_ok=True)
            (self.root / rel).write_bytes(str(i).encode())
            entries[rel] = {"source": rel, "last_ms": 1,
                            "extract_sha256": hashlib.sha256(str(i).encode()).hexdigest()}
            i += 1
        manifest = {"files": list(entries.values())}
        if patch:
            patch(manifest)
        raw = json.dumps(manifest).encode()
        (self.root / check.MANIFEST_NAME).write_bytes(raw)
        check.MANIFEST_SHA256 = hashlib.sha256(raw).hexdigest()

    def bad(self, text=None):
        with self.assertRaises(check.CheckError) as cm:
            check.verify(self.root)
        if text:
            self.assertIn(text, str(cm.exception))

    def test_ok(self):
        self.finish()
        n = len(self.bars)
        self.assertEqual(check.verify(self.root), {"files": 577, "candles": 5 * n, "funding": 15})

    def test_manifest_hash_mismatch(self):
        self.finish()
        check.MANIFEST_SHA256 = "0" * 64
        self.bad("SHA256")

    def test_wrong_file_count(self):
        self.finish(count=576)
        self.bad("576")

    def test_last_ms_at_cutoff(self):
        def p(m): m["files"][0]["last_ms"] = check.END_MS
        self.finish(patch=p)
        self.bad("last_ms")

    def test_last_ms_bool_rejected(self):
        def p(m): m["files"][0]["last_ms"] = True
        self.finish(patch=p)
        self.bad("last_ms")

    def test_missing_field(self):
        def p(m): del m["files"][0]["source"]
        self.finish(patch=p)
        self.bad("source")

    def test_extract_hash_mismatch(self):
        def p(m): m["files"][0]["extract_sha256"] = "a" * 64
        self.finish(patch=p)
        self.bad("extract_sha256")

    def test_path_escape(self):
        def p(m): m["files"][-1]["source"] = "../x"
        self.finish(patch=p)
        self.bad("Pfad")

    def test_absolute_path(self):
        def p(m): m["files"][-1]["source"] = "/etc/passwd"
        self.finish(patch=p)
        self.bad("Pfad")

    def test_symlink(self):
        self.finish()
        target = self.root / "m193" / "ETH.json"
        real = self.root / "real.json"
        target.rename(real)
        target.symlink_to(real)
        self.bad("Symlink")

    def test_gap_in_bars(self):
        bars = _bars()
        del bars[10]
        self.write("m193/ETH.json", {"bars": bars, "rates": self.rates})
        self.finish()
        self.bad("bars")

    def test_bar_off_grid(self):
        bars = _bars()
        bars[5]["time"] += 1
        self.write("m195transfer/SOL.json", {"bars": bars, "rates": self.rates})
        self.finish()
        self.bad("Raster")

    def test_bars_into_2027(self):
        bars = _bars() + [{"time": check.END_MS, "open": 1, "high": 1, "low": 1, "close": 1, "volume": 1}]
        self.write("m193/ETH.json", {"bars": bars, "rates": self.rates})
        self.finish()
        self.bad("bars")

    def test_nan_in_bar(self):
        self.finish()
        p = self.root / "m193" / "ETH.json"
        text = p.read_text().replace('"volume": 10', '"volume": NaN', 1)
        p.write_text(text)
        # Manifest-Hash muss zur geänderten Datei passen, sonst greift schon der Hashfehler
        self.entries["m193/ETH.json"]["extract_sha256"] = hashlib.sha256(text.encode()).hexdigest()
        self.finish()
        self.bad("nicht endliche")

    def test_inf_value(self):
        bars = _bars()
        bars[0]["high"] = 1e999  # json -> Infinity beim Parsen
        self.write("m193/ETH.json", {"bars": bars, "rates": self.rates})
        self.finish()
        self.bad()

    def test_bar_missing_key(self):
        bars = _bars()
        del bars[0]["volume"]
        self.write("m193/ETH.json", {"bars": bars, "rates": self.rates})
        self.finish()
        self.bad("OHLCV")

    def test_bar_string_number(self):
        bars = _bars()
        bars[0]["close"] = "1.5"
        self.write("m193/ETH.json", {"bars": bars, "rates": self.rates})
        self.finish()
        self.bad("nicht endlich")

    def test_bars_not_list(self):
        self.write("m193/ETH.json", {"bars": {}, "rates": self.rates})
        self.finish()
        self.bad("Array")

    def test_funding_off_grid(self):
        rates = {str(check.START_MS + 1): 0.1}
        self.write("m195transfer/ADA.json", {"bars": self.bars, "rates": rates})
        self.finish()
        self.bad("Raster")

    def test_funding_2027(self):
        rates = {str(check.END_MS): 0.1}
        self.write("m195transfer/XRP.json", {"bars": self.bars, "rates": rates})
        self.finish()
        self.bad("Funding-Zeit")

    def test_funding_bad_key_and_value(self):
        for rates in ({"abc": 0.1}, {"01": 0.1}, {str(check.START_MS): "x"}, {str(check.START_MS): None}):
            self.write("m195transfer/DOGE.json", {"bars": self.bars, "rates": rates})
            self.finish()
            self.bad()

    def test_missing_data_file(self):
        self.finish()
        (self.root / "m195transfer" / "ADA.json").unlink()
        self.bad()


if __name__ == "__main__":
    unittest.main()
