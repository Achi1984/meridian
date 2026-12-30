"""Append verified ZIPs for the two previously stopped BTC strategies. Never alter the core."""
import json
import os
import subprocess
import tempfile
import zipfile
import time
from pathlib import Path
from archive import GRID, SCALP, ARTIFACTS, LIMIT, HASH, check, encode, load, verify, create, valid_artifact
from retire import persist, reread

ROOT = Path('archive/paper-bots')


def api(path):
    return subprocess.check_output(['gh', 'api', 'repos/Achi1984/meridian/actions/' + path])


def inventory(bot):
    outputs = {}
    workflow, names = next(iter(ARTIFACTS[bot].items()))
    for name in names:
        page = 1
        while True:
            batch = json.loads(api(f'artifacts?name={name}&per_page=100&page={page}'))
            for a in batch['artifacts']:
                run = a['workflow_run']
                if run['head_branch'] != 'main' or run['repository_id'] != run['head_repository_id']:
                    continue
                check(a['name'] == name and type(a['id']) is int and HASH.fullmatch(run['head_sha'])
                      and a['size_in_bytes'] <= LIMIT and type(run['id']) is int, 'artifact metadata')
                outputs[a['id']] = dict(id=a['id'], name=name, workflow=workflow, head_sha=run['head_sha'],
                                        run_id=run['id'], digest=a.get('digest'), expired=a['expired'],
                                        created_at=a['created_at'])
            if page*100 >= batch['total_count']:
                break
            page += 1
    check(outputs, 'no verified main artifacts')
    return outputs


def append(vault, bot, stage, files, core, gaps):
    path = ROOT/bot/'supplements'/stage
    check(not (vault/path).exists(), 'supplement exists')
    meta = {k:core[k] for k in ('bot','schema','fromUTC','toUTC','commits')}
    sha, _ = create(vault/path, bot, files, dict(meta, gaps=gaps))
    commit = persist(vault, path, 'Preserve ' + bot + ' evidence · ' + stage + ' (#3231)')
    with tempfile.TemporaryDirectory() as tmp:
        readback = Path(tmp)/'verify'
        reread(readback, vault, commit, path)
        check(verify(readback/path,bot) == (sha,gaps), 'remote checksum failure')
    print('SUPPLEMENT',bot,stage,len(files),sha,commit,flush=True)


def save(vault, bot, number):
    root = vault/ROOT/bot
    verify(root/'core',bot)
    core = load((root/'core/manifest.json').read_bytes())
    if bot == GRID and Path('grid-source.json').is_file() and not (root/'supplements/replay').exists():
        from grid_replay import replay
        data = Path('grid-source.json').read_bytes()
        final = load((root/'core/source/paper-dashboard-data/btc-grid-paper.json').read_bytes())
        try:
            trace = replay(load(data),final)
        except (ValueError, KeyError, TypeError):
            print('::warning::Grid execution replay could not be reconciled')
        else:
            append(vault,bot,'replay',{'candles.json':data,'execution.json':encode(trace)},core,[])
    items = inventory(bot)
    done, declined = set(), set()
    for folder in (root/'supplements').glob('batch-*'):
        verify(folder, bot)
        declined.update(load((folder/'rejected.json').read_bytes()))
        done.update(int(path.stem) for path in folder.glob('*.zip'))
    pending = [a for k,a in sorted(items.items()) if k not in done and not a['expired']]
    queue = [a for a in pending if a['id'] not in declined]
    saved, rejected = {}, []
    run = os.environ['GITHUB_RUN_ID']+'-'+os.environ['GITHUB_RUN_ATTEMPT']
    # A rejected ZIP never prevents a later verified ZIP from being saved.
    for item in queue[:number]:
        aid = item['id']
        try:
            raw = api(f'artifacts/{aid}/zip')
            valid_artifact(bot,item,raw)
        except subprocess.CalledProcessError:
            print('::warning::Interrupted download. Preserving validated subset.')
            break
        except (ValueError,KeyError,TypeError,zipfile.BadZipFile):
            rejected.append(aid)
            continue
        saved[f'{aid}.zip'] = raw
        time.sleep(.25)
    gaps = []
    remaining = len(pending)-len(saved)
    if remaining:
        gaps.append(str(remaining)+' downloads pending')
    expired = sum(x['expired'] for x in items.values() if x['id'] not in done)
    if expired:
        gaps.append(str(expired)+' expired')
    print('ARTIFACTS',bot,'eligible',len(items),'new',len(saved),'remaining',remaining,
          'expired',expired,'rejected',rejected[:8],flush=True)
    if saved or rejected or (not done and not declined):
        saved['inventory.json'] = encode(list(items.values()))
        saved['rejected.json'] = encode(rejected)
        append(vault,bot,'batch-'+run,saved,core,gaps)
    if gaps:
        print('::warning::'+bot+' · '+', '.join(gaps))
    return not gaps, len(queue) - sum(k.endswith('.zip') for k in saved) - len(rejected)


if __name__ == '__main__':
    check(os.environ.get('GITHUB_REF') == 'refs/heads/main' and os.environ.get('GITHUB_REPOSITORY') == 'Achi1984/meridian',
          'only main in the owner repository')
    complete, unattempted = True, 0
    for bot in (SCALP,GRID):
        rate = json.loads(subprocess.check_output(['gh','api','rate_limit']))['resources']['core']
        # Protect the existing jobs' shared quota. Reserve at least half the hourly allowance.
        budget = min(350, max(0,rate['remaining']-rate['limit']//2-40))
        print('Download budget',budget,flush=True)
        if budget < 1:
            complete = False
            unattempted += 1
            break
        ready, left = save(Path('vault'),bot,budget)
        complete &= ready
        unattempted += left
    if not complete:
        print('::warning::Incomplete BTC evidence. See per-bot counts and validated manifests.')
        if not unattempted:
            raise SystemExit('Missing or unverified ZIPs require individual investigation.')
        if os.getenv('GITHUB_STEP_SUMMARY'):
            with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as summary:
                print('**Teilsicherung.** Weitere Belege ausständig. Kein vollständiger Archivnachweis.', file=summary)
    else:
        print('All listed public main ZIPs stored and verified.')
