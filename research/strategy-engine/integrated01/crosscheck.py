"""Use only locally reviewed Python references from #3982 and #3983."""
import argparse
from dataclasses import replace
from pathlib import Path
import runpy

from cycle import decide
from replay import fixtures, windows


def check(valid, classify):
    total = damaged = 0
    for snap, ts in windows(fixtures()[0]):
        out = decide(snap, ts)
        if not valid(snap.rows, ts) or out.status != 'observed':
            raise ValueError(f'window {ts}')
        if classify([r[1] for r in snap.rows]) != (out.base, out.phase):
            raise ValueError(f'phase {ts}')
        total += 1
        for rows in (snap.rows[:-1], [snap.rows[1]] + snap.rows[1:],
                     snap.rows[:-1] + [(ts, 1, 1440)], snap.rows[:-1] + [(ts-86400, 1, 1439)]):
            if valid(rows, ts) or decide(replace(snap, rows=rows), ts).status == 'observed':
                raise ValueError(f'accepted corrupt data {ts}')
            damaged += 1
    print(f'{total} UTC windows and phases confirmed, {damaged} invalid windows rejected')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('copilot', type=Path)
    parser.add_argument('claude', type=Path)
    args = parser.parse_args()
    check(runpy.run_path(str(args.copilot))['valid'], runpy.run_path(str(args.claude))['classify'])
