"""One cohort only. Runs within the shared top100-runner-paper concurrency group."""
import argparse
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from archive import STABLE, HASH, build, create, git, verify, check, encode, digest, load

PREFIX = Path('archive/paper-bots') / STABLE
DASH = 'paper-dashboard-data'
ARCH = 'paper-archive'
PAIR = (STABLE + '.json', STABLE + '-state.json')


def eligible(metrics):
    return set(metrics) == {'baseline', 'excludeUsdStablecoins'} and all(
        m['closed'] >= 30 and (m['realizedUSDT'] < 0 or
           (m['profitFactor'] is not None and m['profitFactor'] < 1))
        for m in metrics.values())


def persist(repo, subpath, message):
    git(repo, 'add', '-f', '--', str(subpath))
    git(repo, '-c', 'user.name=Meridian Archive', '-c', 'user.email=github-actions[bot]@users.noreply.github.com',
        'commit', '-m', message)
    git(repo, 'push', 'origin', 'HEAD:refs/heads/' + ARCH)
    return git(repo, 'rev-parse', 'HEAD').decode().strip()


def remote(repo, ref):
    # A separate object store forces the published data to travel back over Git.
    git(repo, 'fetch', '--depth=1', '--no-tags', 'origin', ref)
    return git(repo, 'rev-parse', 'FETCH_HEAD').decode().strip()


def reread(work, root, expected, path):
    git('.', 'init', '-q', str(work))
    git(work, 'remote', 'add', 'origin', git(root, 'remote', 'get-url', 'origin').decode().strip())
    check(remote(work, 'refs/heads/' + ARCH) == expected, 'archive changed during verification')
    git(work, 'checkout', '--quiet', expected, '--', str(path))


def verify_receipt(published, archive):
    row = load((archive/PREFIX/'stopped.json').read_bytes())
    check(row['status'] == 'stopped' and row['bot'] == STABLE, 'wrong receipt')
    check(HASH.fullmatch(row['archive_commit']) and
          Path(row['path']).parent == PREFIX/'snapshots' and HASH.fullmatch(Path(row['path']).name),
          'invalid archive reference')
    check(len(row['manifest_sha256']) == 64 and
          all(x in '0123456789abcdef' for x in row['manifest_sha256']), 'bad manifest digest')
    for key, name in zip(('report_sha256','state_sha256'), PAIR):
        check(row[key] == digest((published/name).read_bytes()), 'stopped ledger changed')
    return row


def retire(published, archive):
    folder = archive / PREFIX
    marker = folder / 'stopped.json'
    if marker.is_file():
        row = verify_receipt(published, archive)
        check(verify(archive/row['path'], STABLE) == (row['manifest_sha256'], []), 'invalid frozen archive')
        print('Stable A/B archived', row['manifest_sha256'])
        return
    revision = git(published, 'rev-parse', 'HEAD').decode().strip()
    source = load((published/PAIR[0]).read_bytes())['sourceRevision']
    check(HASH.fullmatch(source), 'unknown source')
    pins = {'main':git('.', 'rev-parse', 'HEAD').decode().strip(), DASH:revision, 'spot-discovery':source}
    for ref in (revision,source):
        check(remote('.', ref) == ref, 'unpinned source')
    args = argparse.Namespace(repo=Path('.'), states=None, artifacts=None)
    files, meta = build(STABLE, pins, args)
    from runner_review import reconcile
    report, ledger = [load(files['source/' + DASH + '/' + name]) for name in PAIR]
    for arm in ('baseline', 'excludeUsdStablecoins'):
        reconcile(ledger['accounts'][arm], report['arms'][arm], {})
    check(eligible(load(files['metrics.json'])) and not meta['gaps'], 'not eligible for automatic stop')
    check('upload-artifact' not in Path('.github/workflows/top100-runner-paper.yml').read_text(),
          'new artifacts require separate verification')
    check(STABLE not in Path('scripts/research/recover_bot_starts.py').read_text() and
          'top100-runner-paper' not in Path('scripts/research/recover_bot_starts.py').read_text(),
          'check recovery allowlist')
    base = PREFIX / 'snapshots' / revision
    sha, gaps = create(archive/base, STABLE, files, meta)
    check(not gaps, 'incomplete archive')
    if git(archive, 'status', '--porcelain', '--', str(base)):
        commit = persist(archive, base, 'Archive final Stable A/B observations before stop (#3231)')
    else:
        commit = git(archive,'rev-parse','HEAD').decode().strip()
    with tempfile.TemporaryDirectory() as tmp:
        readback = Path(tmp)/'verify'
        reread(readback, archive, commit, base)
        check(verify(readback/base, STABLE) == (sha, []), 'remote checksum failure')
    latest = remote(published, 'refs/heads/' + DASH)
    for name in PAIR:
        check(git(published, 'rev-parse', latest+':'+name) == git(published, 'rev-parse', revision+':'+name),
              'new Stable A/B results arrived, do not stop')
    receipt = encode(dict(status='stopped', bot=STABLE, stopped_at=datetime.now(timezone.utc).isoformat(),
                          manifest_sha256=sha, archive_commit=commit, path=str(base),
                          report_sha256=digest((published/PAIR[0]).read_bytes()),
                          state_sha256=digest((published/PAIR[1]).read_bytes())))
    marker.write_bytes(receipt)
    final = persist(archive, PREFIX / 'stopped.json', 'Retire only Stable A/B after independent Git readback (#3231)')
    with tempfile.TemporaryDirectory() as tmp:
        readback = Path(tmp)/'verify'
        reread(readback, archive, final, PREFIX / 'stopped.json')
        check((readback/PREFIX/'stopped.json').read_bytes() == receipt, 'receipt readback failure')
    print('STABLE_STOP',sha,commit,final)


if __name__ == '__main__':
    check(os.environ.get('GITHUB_REF') == 'refs/heads/main' and os.environ.get('GITHUB_REPOSITORY') == 'Achi1984/meridian',
          'only main in the owner repository')
    retire(Path('published'), Path('vault'))
