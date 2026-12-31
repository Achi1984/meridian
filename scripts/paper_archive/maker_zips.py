"""Preserve seven-day public Maker108 ZIPs without running the strategy."""
import io
import json
import os
import subprocess
import time
import zipfile
from pathlib import Path

from archive import ARTIFACTS, digest, check, encode, load, valid_artifact, verify
from maker_review import MAKER, snapshot
from supplement import ROOT, api, append, inventory

SEED_HASH = 'sha256:40becb06687eb7a95d0c854618ab8eab9ac23daac221c2c54bb3701a60a7fbf2'
WORKFLOW = 'maker108.yml'
NAME = 'maker108-snapshot'
MEMBERS = {'state.json', 'events.json', 'depth.json', 'previous', 'Dashboard.md'}
SPEC = {WORKFLOW: {NAME: sorted(MEMBERS)}}


def validate_state(state):
    check(isinstance(state, dict) and all(isinstance(state.get(k), dict)
          for k in ('positions', 'pending')), 'wrong position or order map')
    snapshot(state)


def validate(item, raw):
    valid_artifact(MAKER, item, raw)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check(set(z.namelist()) == MEMBERS, 'missing Maker evidence')
        validate_state(load(z.read('state.json')))
        events = load(z.read('events.json'))
        check(isinstance(events, list) and all(isinstance(item, dict) for item in events)
              and isinstance(load(z.read('depth.json')), dict), 'wrong Maker evidence')


def seed_ids(folder):
    # This separate archive precedes the supplemental batches. GitHub expires
    # run artifacts after seven days, so recheck the bytes, not just the IDs.
    index = (folder/'inventory.json').read_bytes()
    check('sha256:' + digest(index) == SEED_HASH, 'unexpected oldest batch')
    ids = set()
    for item in load(index):
        aid = item['id']
        check(type(aid) is int and aid > 0 and aid not in ids, 'duplicate seed')
        data = (folder/f'{aid}.zip').read_bytes()
        check(len(data) == item['bytes'], 'wrong seed size')
        validate(item, data)
        ids.add(aid)
    check(len(ids) == 100, 'oldest batch incomplete')
    return ids


def collect(vault, budget, initial=()):
    root = vault / ROOT / MAKER
    verify(root / 'core', MAKER)
    core = load((root / 'core/manifest.json').read_bytes())
    done, declined = set(initial), set()
    for folder in (root / 'supplements').glob('maker-zips-*'):
        verify(folder, MAKER)
        done.update(int(p.stem) for p in folder.glob('*.zip'))
        previous = load((folder / 'rejected.json').read_bytes())
        check(isinstance(previous, list) and all(type(i) is int and i > 0 for i in previous),
              'invalid rejection history')
        declined.update(previous)
    declined -= done
    seen = done | declined
    items = inventory(MAKER)
    expired = [i for i in items if i not in seen and items[i]['expired']]
    pending = sorted((v for i, v in items.items() if not v['expired'] and i not in seen),
                     key=lambda v: (v['created_at'], v['id']))
    saved, rejected = {}, []
    for item in pending[:budget]:
        aid = item['id']
        try:
            raw = api(f'artifacts/{aid}/zip')
        except subprocess.CalledProcessError:
            break
        try:
            validate(item, raw)
        except Exception:  # Malformed ZIP/JSON must not discard earlier validated evidence.
            rejected.append(aid)
            continue
        saved[f'{aid}.zip'] = raw
        time.sleep(0.25)
    remaining = len(pending) - len(saved) - len(rejected)
    gaps = [f'{remaining} verfügbar und noch nicht gesichert', f'{len(expired)} abgelaufen',
            f'{len(declined) + len(rejected)} separat abgewiesen']
    print('Maker108', len(saved), 'neue ZIPs', gaps, 'abgewiesen', rejected, flush=True)
    if saved or rejected or (not done and not declined and expired and not any((root / "supplements").glob("maker-zips-*"))):
        run = os.environ['GITHUB_RUN_ID'] + '-' + os.environ['GITHUB_RUN_ATTEMPT']
        saved.update({'inventory.json': encode(list(items.values())), 'rejected.json': encode(rejected)})
        append(vault, MAKER, 'maker-zips-' + run, saved, core, gaps if remaining or expired or declined or rejected else [])
    check(not remaining and not expired and not declined and not rejected, 'Partial preservation. See counts and inventory. No stop.')


if __name__ == '__main__':
    check(os.environ.get('GITHUB_REF') == 'refs/heads/main'
          and os.environ.get('GITHUB_REPOSITORY') == 'Achi1984/meridian', 'only owner main')
    rate = json.loads(subprocess.check_output(['gh', 'api', 'rate_limit']))['resources']['core']
    budget = min(320, rate['remaining'] - rate['limit'] // 2 - 40)
    check(budget > 0, 'preserve API capacity')
    # Only this dedicated process includes Maker in the existing archive allowlist.
    ARTIFACTS[MAKER] = SPEC
    collect(Path('vault'), budget, seed_ids(Path('oldest/maker108-20261224')))
