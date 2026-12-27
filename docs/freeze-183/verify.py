"""Offline attestation only. Does not import strategy code or open market data."""
from pathlib import Path
import hashlib
import sys

HERE = Path(__file__).resolve().parent
PINS = {
    'freeze.json':'839b9264ba5d11698433c5faf2b667fe0f015256952c5dddc0fb204315aa4dde',
    'STATISTIK.md':'cbce4780fc2a96868095977d08dc5d685bffc77b098398c7852a156b2df0372f',
    'historical-plan.txt':'e270e48ebe1b4657ae56fa77af92281ce43fdc23e8f7c113e644f277ed24c87f',
    'source_files.sha256':'69026afc4f9df96377ce427e8c6b2427d242d0a38d15d6d59f856da275a0d3fd'
}

def read(path, digest):
    if path.is_symlink() or not path.is_file():
        raise ValueError(path.name)
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(path.name)
    return raw

def check(folder, source):
    files = {name:read(folder/name,h) for name,h in PINS.items()}
    manifest = files['source_files.sha256'].decode().splitlines()
    for line in manifest:
        h, name = line.split()
        read(source/name, h)
    return len(manifest)

if __name__ == '__main__':
    print(check(HERE, Path(sys.argv[1])), 'source files verified / LOCKED / no authorization')
