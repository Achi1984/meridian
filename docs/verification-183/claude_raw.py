"""Offline-Prüfung des privat entpackten M19.183-Archivs.

Nur Standardbibliothek, kein Netzwerk, keine Strategie, keine PnL.
Aufruf: verify(root) mit pathlib.Path des entpackten Archivs.
Gibt nur {"files", "candles", "funding"} zurück. Jeder Fehler -> CheckError.
Stichtag: 30.11.2026 UTC (Ende exklusiv 2026-12-01), 2027 gesperrt.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path, PurePosixPath

MANIFEST_SHA256 = "38dfe7e84ad26a89ca4585f2bc28629bb194815fd88d1cba71cc16953bf67690"
MANIFEST_NAME = "archive_manifest.json"
EXPECTED_FILES = 577
START_MS = 1704067200000
END_MS = 1796083200000  # exklusiv
BAR_STEP_MS = 900000
FUNDING_STEP_MS = 28800000
DATA_FILES = (
    "m193/ETH.json",
    "m195transfer/ADA.json",
    "m195transfer/DOGE.json",
    "m195transfer/SOL.json",
    "m195transfer/XRP.json",
)
BAR_KEYS = ("time", "open", "high", "low", "close", "volume")
_HEX = set("0123456789abcdef")


class CheckError(Exception):
    pass


def _fail(msg):
    raise CheckError(msg)


def _reject_constant(name):
    raise CheckError(f"nicht endliche Zahl im JSON: {name}")


def _load_json(data: bytes, what: str):
    try:
        return json.loads(data.decode("utf-8"), parse_constant=_reject_constant)
    except CheckError:
        raise
    except (UnicodeDecodeError, ValueError) as exc:
        _fail(f"{what}: kein gültiges JSON ({exc})")


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _is_finite(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _safe_path(root: Path, rel: str) -> Path:
    """Relativer Pfad innerhalb root, ohne Fluchten und ohne Symlinks."""
    if not isinstance(rel, str) or not rel or "\\" in rel or "\x00" in rel:
        _fail(f"ungültiger Pfad: {rel!r}")
    p = PurePosixPath(rel)
    if p.is_absolute() or any(part in ("", ".", "..") for part in p.parts):
        _fail(f"Pfadflucht oder unzulässiger Pfad: {rel!r}")
    cur = root
    for part in p.parts:
        cur = cur / part
        if cur.is_symlink():
            _fail(f"Symlink nicht erlaubt: {rel!r}")
    try:
        cur.resolve(strict=True).relative_to(root.resolve(strict=True))
    except (OSError, ValueError):
        _fail(f"Pfad fehlt oder liegt außerhalb des Archivs: {rel!r}")
    if not cur.is_file():
        _fail(f"keine reguläre Datei: {rel!r}")
    return cur


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _check_manifest(root: Path) -> int:
    mpath = _safe_path(root, MANIFEST_NAME)
    raw = mpath.read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
        _fail("archive_manifest.json: SHA256 weicht ab")
    manifest = _load_json(raw, MANIFEST_NAME)
    if not isinstance(manifest, dict) or "files" not in manifest:
        _fail("Manifest ohne files")
    files = manifest["files"]
    if isinstance(files, dict):
        entries = list(files.values())
    elif isinstance(files, list):
        entries = files
    else:
        _fail("files hat falschen Typ")
    if len(entries) != EXPECTED_FILES:
        _fail(f"files: {len(entries)} statt {EXPECTED_FILES}")
    sources = set()
    for e in entries:
        if not isinstance(e, dict):
            _fail("files-Eintrag ist kein Objekt")
        for k in ("source", "extract_sha256", "last_ms"):
            if k not in e:
                _fail(f"files-Eintrag ohne {k}")
        src, digest, last = e["source"], e["extract_sha256"], e["last_ms"]
        if not isinstance(digest, str) or len(digest) != 64 or set(digest) - _HEX:
            _fail(f"extract_sha256 ungültig: {src!r}")
        if not _is_int(last) or last >= END_MS:
            _fail(f"last_ms nicht < {END_MS}: {src!r}")
        if src in sources:
            _fail(f"doppelte source: {src!r}")
        sources.add(src)
        if _sha256(_safe_path(root, src)) != digest:
            _fail(f"extract_sha256 weicht ab: {src!r}")
    return len(entries)


def _check_bars(bars, name: str) -> int:
    expected = (END_MS - START_MS) // BAR_STEP_MS
    if not isinstance(bars, list) or len(bars) != expected:
        _fail(f"{name}: bars muss Array mit {expected} Kerzen sein")
    for i, b in enumerate(bars):
        if not isinstance(b, dict) or set(b) != set(BAR_KEYS):
            _fail(f"{name}: Kerze {i} ist kein OHLCV-Dict")
        if not _is_int(b["time"]) or b["time"] != START_MS + i * BAR_STEP_MS:
            _fail(f"{name}: Kerze {i} liegt nicht im 900000-ms-Raster")
        for k in BAR_KEYS[1:]:
            if not _is_finite(b[k]):
                _fail(f"{name}: Kerze {i} {k} nicht endlich")
    return len(bars)


def _check_rates(rates, name: str) -> int:
    if not isinstance(rates, dict) or not rates:
        _fail(f"{name}: rates muss nichtleeres Mapping sein")
    for k, v in rates.items():
        if not isinstance(k, str) or not k.isascii() or not k.isdigit():
            _fail(f"{name}: Funding-Schlüssel kein ms-String: {k!r}")
        ms = int(k)
        if str(ms) != k or ms < START_MS or ms >= END_MS or ms % FUNDING_STEP_MS:
            _fail(f"{name}: Funding-Zeit {k} außerhalb Bereich oder Raster")
        if not _is_finite(v):
            _fail(f"{name}: Funding {k} nicht endlich")
    return len(rates)


def verify(root) -> dict:
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        _fail("root ist kein Verzeichnis")
    files = _check_manifest(root)
    candles = funding = 0
    for rel in DATA_FILES:
        data = _load_json(_safe_path(root, rel).read_bytes(), rel)
        if not isinstance(data, dict) or "bars" not in data or "rates" not in data:
            _fail(f"{rel}: bars/rates fehlen")
        candles += _check_bars(data["bars"], rel)
        funding += _check_rates(data["rates"], rel)
    return {"files": files, "candles": candles, "funding": funding}
