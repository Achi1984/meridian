"""One continuous frozen journal, first attempts only. No network access."""
import json
from pathlib import Path
import sys

from gaps import checked, collect, diagnose, MIN
from portfolio131 import report


def replay(bundle, folder, pins):
    checked(bundle, pins['journal'])
    args = json.loads(bundle.read_text())
    if set(args) != set('trades opens pins boundaries begin end'.split()):
        raise ValueError('expected one journal with a fixed time range')
    lo, hi = args['begin'], args['end']
    rows, books = collect(folder, pins['original'], lo-MIN, hi)
    audit = report(**args, rows=rows, books=books)
    return diagnose(audit, (rows, books), ([], []))


if __name__ == '__main__':
    journal, directory, manifest = map(Path, sys.argv[1:])
    print(json.dumps(replay(journal, directory, json.loads(manifest.read_text())),
                     allow_nan=False, sort_keys=True, indent=2))
