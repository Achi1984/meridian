"""Build ONE long QF131 audit from a frozen input bundle, entirely offline."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'qf131'))
from portfolio131 import report

if __name__ == '__main__':
    with open(sys.argv[1]) as source:
        bundle = json.load(source)
    if set(bundle) != set('trades opens pins boundaries rows books begin end'.split()):
        raise ValueError('expected QF131 inputs')
    print(json.dumps(report(**bundle), allow_nan=False, sort_keys=True))
