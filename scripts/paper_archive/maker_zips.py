"""Preserve seven-day public Maker108 ZIPs without running the strategy."""
import io
import json
import os
import subprocess
import time
import zipfile
from pathlib import Path

from archive import ARTIFACTS, check, encode, load, valid_artifact, verify
from maker_review import MAKER, snapshot
from supplement import ROOT, api, append, inventory

WORKFLOW = 'maker108.yml'
NAME = 'maker108-snapshot'
MEMBERS = {'state.json', 'events.json', 'depth.json', 'previous', 'Dashboard.md'}
SPEC = {WORKFLOW: {NAME: sorted(MEMBERS)}}


def validate(item, raw):
    valid_artifact(MAKER, item, raw)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check(set(z.namelist()) == MEMBERS, 'missing Maker evidence')
        snapshot(load(z.read('state.json')))
        check(isinstance(load(z.read('events.json')), list)
              and isinstance(load(z.read('depth.json')), dict), 'wrong Maker evidence')


def collect(vault, budget):
    root = vault / ROOT / MAKER
    verify(root / 'core', MAKER)
    core = load((root / 'core/manifest.json').read_bytes())
    done = set()
    for folder in (root / 'supplements').glob('maker-zips-*'):
        verify(folder, MAKER)
        done.update(int(p.stem) for p in folder.glob('*.zip'))
    items = inventory(MAKER)
    expired = [i for i in items if i not in done and items[i]['expired']]
    pending = sorted((v for i, v in items.items() if not v['expired'] and i not in done),
                     key=lambda v: (v['created_at'], v['id']))
    saved, rejected = {}, []
    for item in pending[:budget]:
        aid = item['id']
        try:
            raw = api(f'artifacts/{aid}/zip')
            validate(item, raw)
        except subprocess.CalledProcessError:
            break
        except (ValueError, KeyError, TypeError, zipfile.BadZipFile):
            rejected.append(aid)
            continue
        saved[f'{aid}.zip'] = raw
        time.sleep(0.25)
    remaining = len(pending) - len(saved)
    gaps = [f'{remaining} verfügbar und noch nicht gesichert', f'{len(expired)} abgelaufen']
    print('Maker108', len(saved), 'neue ZIPs', gaps, 'abgewiesen', rejected, flush=True)
    if saved or rejected or (not done and expired):
        run = os.environ['GITHUB_RUN_ID'] + '-' + os.environ['GITHUB_RUN_ATTEMPT']
        saved.update({'inventory.json': encode(list(items.values())), 'rejected.json': encode(rejected)})
        append(vault, MAKER, 'maker-zips-' + run, saved, core, gaps if remaining or expired else [])
    check(not remaining and not expired, 'Partial preservation. See counts and inventory. No stop.')


if __name__ == '__main__':
    check(os.environ.get('GITHUB_REF') == 'refs/heads/main'
          and os.environ.get('GITHUB_REPOSITORY') == 'Achi1984/meridian', 'only owner main')
    rate = json.loads(subprocess.check_output(['gh', 'api', 'rate_limit']))['resources']['core']
    budget = min(320, rate['remaining'] - rate['limit'] // 2 - 40)
    check(budget > 0, 'preserve API capacity')
    # Only this dedicated process includes Maker in the existing archive allowlist.
    ARTIFACTS[MAKER] = SPEC
    collect(Path('vault'), budget)
