"""Offline, append-only snapshots of an explicit allowlist of public paper ledgers."""
import argparse
import base64
import gzip
import io
import json
import re
import subprocess
import tempfile
from decimal import Decimal
import zipfile
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path

from catalog import ARTIFACTS, GRID, SCALP, STABLE, VOLUME, REVERSAL
from evidence import check, grid, scalp, stable, volume, reversal

HASH = re.compile('[0-9a-f]{40}')
ROOT = Path(__file__).parent
HISTORY_START = {GRID: '9c115ee693948acc5a091fba234d4598d03da15f',
                 SCALP: '87b2a8e53dfd082ace931e995f1d61b4d5450188'}
LIMIT = 16 * 1024 * 1024


def digest(data):
    return sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False,
                       separators=(',', ':')) + '\n').encode()


def public(data):
    text = data.decode('utf-8')
    check(not re.search(r'-----BEGIN [\w ]*PRIVATE KEY|github_pat_|gh[pousr]_[A-Za-z0-9]{28}|'
                        r'(?i:"(?:password|authorization|access_?token|private_?key|api_?key|'
                        r'secret|passphrase|device_?token|pionex|depot|walletAddress)"\s*:)', text),
          'sensitive data marker')
    return text


def load(data):
    def pairs(items):
        result = dict(items)
        check(len(result) == len(items), 'duplicate JSON key')
        return result
    value = json.loads(public(data), object_pairs_hook=pairs)
    encode(value)  # Reject NaN and infinity.
    return value


def validate_report(bot, data):
    d = load(data)
    if bot in (GRID, SCALP):
        base = {'asOf', 'phase'}
        allowed, required = ({
            GRID: ('accountStates accounts archiveAt archiveFills bars decemberWindow decisions '
                   'fixedGridBuyPause holdEquity lastClose modelGateBars modelPauseComparison trainingFills',
                   'accounts bars decisions'),
            SCALP: ('activityFilterComparison balance basis closed coverage cursor entryTimingResults '
                    'lastBatch minutes nextEntry position quoteAudit start timeoutComparison trades',
                    'balance closed cursor start trades'),
        })[bot]
        check(isinstance(d, dict) and set(required.split()) | base <= set(d) <= set(allowed.split()) | base,
              'unexpected public report schema')
    return d


def git(repo, *args):
    return subprocess.check_output(['git', '--no-replace-objects', '-C', str(repo), *args])


def unpack_history(repo, revision, bot):
    path = bot + '.json'
    raw = git(repo, 'log', '--format=%H', '--raw', '--no-abbrev', revision, '--', path)
    rows = []
    for line in raw.decode().splitlines():
        if HASH.fullmatch(line):
            commit = line
        if line.startswith(':'):
            _, mode, _, oid, status, filename = line.split()
            check(mode == '100644' and status in ('A', 'M') and path == filename, 'abnormal history')
            rows.append((commit, oid))
    rows.reverse()
    check(rows and rows[0][0] == HISTORY_START[bot], 'incomplete Git history')
    source = b''.join(oid.encode() + b'\n' for _, oid in rows)
    # Stream all objects in one batch. Data comes from the fixed path above, never the whole branch.
    inp = io.BytesIO(subprocess.check_output(['git', '--no-replace-objects', '-C', str(repo),
                                              'cat-file', '--batch'], input=source))
    buf, reports = io.BytesIO(), []
    with gzip.GzipFile(fileobj=buf, mode='wb', mtime=0) as out:
        for commit, oid in rows:
            found, kind, size = inp.readline().decode().split()
            check(kind == 'blob' and oid == found and 0 < int(size) <= LIMIT, 'invalid report')
            data = inp.read(int(size))
            check(inp.read(1) == b'\n', 'truncated report')
            reports.append(validate_report(bot, data))
            out.write(encode(dict(commit=commit, blob=oid, sha256=digest(data), bytes=len(data),
                                  base64=base64.b64encode(data).decode())))
    return buf.getvalue(), reports


def valid_artifact(bot, item, data):
    spec = ARTIFACTS[bot][item['workflow']]
    key = item['name']
    if bot == VOLUME and re.fullmatch('lab180-[1-9][0-9]*', key):
        key = 'lab180-*'
    check(key in spec and len(data) <= LIMIT and item['digest'] == 'sha256:' + digest(data),
          'unknown or corrupt artifact')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = archive.namelist()
        check(names and data.startswith(b'PK\x03\x04') and not archive.comment
              and data[-22:-18] == b'PK\x05\x06' and len(set(names)) == len(names)
              and set(names) <= set(spec[key])
              and sum(m.file_size for m in archive.infolist()) <= LIMIT, 'invalid ZIP layout')
        for member in archive.infolist():
            check(not member.comment and member.external_attr >> 28 != 10, 'unsafe member')
            raw = archive.read(member)
            if member.filename.endswith('.json'):
                if member.filename in ('report.json', 'replay.json'):
                    validate_report(bot, raw)
                elif member.filename == 'fixed-grid-buy-pause.json':
                    check(load(raw)['protocol'] == 'btc-fixed-grid-buy-pause-v1', 'unknown grid study')
                else:
                    check(isinstance(load(raw), (list, dict)), 'invalid artifact report')
            elif member.filename == 'Dashboard.md':
                public(raw)
            else:
                value = raw.decode().strip()
                check(HASH.fullmatch(value) or member.filename == 'prior' and value == 'none',
                      'invalid base reference')


def artifacts(bot, folder, files, gaps):
    if not any(ARTIFACTS[bot].values()):
        return
    if not folder:
        gaps.append('Actions-Inventar fehlt')
        return
    inventory = load((folder / 'inventory.json').read_bytes())
    check(isinstance(inventory, list), 'expected an inventory array')
    saved = []
    for row in inventory:
        if row['workflow'] not in ARTIFACTS[bot]:
            continue
        item = {k: row[k] for k in ('id', 'name', 'workflow', 'run_id', 'head_sha', 'digest', 'expired')}
        aid = item['id']
        check(type(aid) is int and aid > 0 and type(item['run_id']) is int
              and HASH.fullmatch(item['head_sha']) and type(item['expired']) is bool
              and re.fullmatch('[a-zA-Z0-9_.-]+', item['name'])
              and (item['digest'] is None or re.fullmatch('sha256:[a-f0-9]{64}', item['digest'])),
              'invalid metadata')
        saved.append(item)
        if item['expired']:
            continue
        src = folder / f'{aid}.zip'
        check(src.is_file() and not src.is_symlink() and src.stat().st_size <= LIMIT,
              'missing or unsafe artifact')
        data = src.read_bytes()
        valid_artifact(bot, item, data)
        files[f'actions/{aid}.zip'] = data
    check(len({r['id'] for r in saved}) == len(saved), 'duplicate artifact ID')
    expired = sum(x['expired'] for x in saved)
    if expired:
        gaps.append(f'{expired} abgelaufene Actions-Artefakte')
    if not saved:
        gaps.append('Keine Actions-Artefakte belegt')
    files['actions/inventory.json'] = encode(sorted(saved, key=lambda x: x['id']))


def sources(repo, main, bot):
    workflow = next(iter(ARTIFACTS[bot]))
    paths = ['.github/workflows/' + workflow]
    paths += ['scripts/research/' + x + '.py' for x in {
        GRID: ['btc_grid_paper', 'btc_grid_window', 'btc_grid_decline', 'okx_rejection_paper',
               'btc_paper_archive'],
        SCALP: ['btc_scalp_paper', 'compare_btc_scalp_timeouts', 'okx_rejection_paper',
                'short_radar', 'short_radar_comparison', 'daytrader_tp1_shadow',
                'sample_scalp_timeout', 'publish_btc_scalp', 'paper_dashboard_git'],
        STABLE: ['okx_eea_spot_depth'],
    }.get(bot, [])]
    if bot == STABLE:
        paths.append('research/rank_replay.py')
        paths += [p for p in git(repo, 'ls-tree', '-r', '--name-only', main,
                                 '--', 'scripts/research').decode().splitlines()
                  if re.fullmatch('scripts/research/top100_runner_[a-z_]+[.]py', p)]
    if bot in REVERSAL or bot == VOLUME:
        dirs = ['scripts/' + name for name in (
            ['lab180', 'lab175', 'v12'] if bot == VOLUME else
            ['v12', 'algo_lab', 'icp_lab', 'reversal120', 'reversal240', 'reversal480',
             'alt240', 'lab90', 'basket96', 'corr97'])]
        paths += [p for p in git(repo, 'ls-tree', '-r', '--name-only', main, '--',
                                 *dirs).decode().splitlines()
                  if p.split('/')[1] and p.rsplit('/', 1)[0] in dirs
                  and re.fullmatch('(?!test_)[a-zA-Z0-9_]+[.]py', Path(p).name)]
        if bot.endswith('-5000'):
            paths.extend(['scripts/lab102/' + f for f in ('README.md', 'results.csv', 'RESULTS.md')])
    files = {}
    for path in paths:
        raw = git(repo, 'cat-file', 'blob', main + ':' + path)
        public(raw)
        files['rules/' + path] = raw
    return files


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).isoformat()


def build(bot, pins, args):
    repo, states = args.repo, args.states or args.repo
    used = {'main': pins['main']}
    check(all(HASH.fullmatch(s) for s in pins.values()), 'unpinned source')
    gaps, positions = [], []
    files = sources(repo, pins['main'], bot)

    def add(ref, name):
        used[ref] = pins[ref]
        raw = git(states if ref.startswith('v12-') else repo, 'cat-file', 'blob', pins[ref] + ':' + name)
        files['source/' + ref + '/' + name] = raw
        if name.endswith('.json'):
            return load(raw)
        if name.endswith('.gz'):
            check(len(raw) < LIMIT, 'oversize discovery file')
            with gzip.GzipFile(fileobj=io.BytesIO(raw)) as inp:
                decoded = inp.read(LIMIT + 1)
            check(len(decoded) <= LIMIT, 'oversize discovery input')
            return load(decoded)
        public(raw)

    if bot in (STABLE, SCALP, GRID):
        d = add('paper-dashboard-data', bot + '.json')
        if bot == STABLE:
            ledger = add('paper-dashboard-data', bot + '-state.json')
            check(d['sourceRevision'] == pins['spot-discovery'], 'wrong discovery revision')
            manifest = add('spot-discovery', 'spot-discovery-state.json.gz')
            add('spot-discovery', 'spot-discovery.json')
            for name in manifest['archives']:
                match = re.fullmatch('spot-discovery-events-([0-9a-f]{64})[.]json[.]gz', name)
                check(match, 'unexpected discovery archive')
                add('spot-discovery', name)
                check(digest(files['source/spot-discovery/' + name]) == match[1], 'event digest mismatch')
            positions, metrics = stable(ledger, d)
            start, end = d['startedAt'], d['asOf']
            idea = 'Top 100 im Ausbruch mit und ohne USD-Stablecoins'
            outcome = ('Beide Varianten realisierten Verluste nach Gebühren. '
                       if all(v['realizedUSDT'] < 0 for v in metrics.values()) else '')
            note = (outcome + 'Differenz nach Stablecoin-Ausschluss '
                    + str(Decimal(d['realizedDeltaUSDT'])) + ' USDT realisiert. '
                    'Ersatzkäufe und Ausführungskosten getrennt prüfen.')
        else:
            packed, reports = unpack_history(repo, pins['paper-dashboard-data'], bot)
            check(reports[-1] == d, 'wrong final report')
            files['history.jsonl.gz'] = packed
            if bot == SCALP:
                trades, metrics = scalp(reports, d)
                files['trades.json'] = encode(trades)
                for duration in ('10', '20'):
                    snapshots = [dict(r['timeoutComparison']['arms'][duration],
                                      start=r['timeoutComparison']['start'])
                                 for r in reports if 'timeoutComparison' in r]
                    shadow, shadow_metrics = scalp(snapshots, dict(snapshots[-1], phase=d['phase']))
                    files[f'shadow/{duration}-trades.json'] = encode(shadow)
                    files[f'shadow/{duration}-metrics.json'] = encode(shadow_metrics)
                start, end = d['start'], d['cursor']
                idea = 'BTC-Ausbruch auf Minutenbasis'
                note = ('Die Abschlüsse blieben vor Funding netto negativ. '
                        'Verzögerte Einstiege separat bewerten. Alle veröffentlichten '
                        'Entscheidungsstände liegen vor, kein Protokoll jeder signalarmen Minute.')
            else:
                positions, metrics = grid(d)
                start, end = 1795881600000, d['lastClose']
                idea = 'BTC-Spot-Grid mit fixen, adaptiven und modellgefilterten Kursen'
                note = ('Alle drei Konten blieben unter Startwert. Der verbleibende BTC-Bestand '
                        'trägt Kursrisiko. Ergebnisse gegen passives Halten vergleichen.')
                if args.artifacts and (args.artifacts / 'grid-source.json').is_file():
                    from grid_replay import replay
                    rows = load((args.artifacts / 'grid-source.json').read_bytes())
                    trace = replay(rows, d)
                    files['reconstruction/candles.json'] = encode(rows)
                    files['reconstruction/decisions.json'] = encode(trace)
                    files['reconstruction/grid_replay.py'] = (ROOT / 'grid_replay.py').read_bytes()
                else:
                    gaps.append('Grid-Berichte enthalten Summen. Einzelbuchungen benötigen bestätigten Replay.')
    else:
        d = add(bot, 'state.json')
        if bot == VOLUME:
            add(bot, 'Dashboard.md')
            add('v12-lab180', 'annual.md')
            add('v12-lab180', 'annual.json')
            metrics = volume(d)
            start, end = d['volume']['created'], d['updated']
            idea = 'V12.176 Volumenausbruch und gesonderter Kaskadenvergleich'
            note = ('Zwei getrennte kleine Stichproben. V12.177 ist eine Binance-Gegenprobe '
                    'statt des laufenden OKX-Kontos. Kein eigener Jahrestest des Kaskadenvergleichs.')
        else:
            names = git(states, 'ls-tree', '--name-only', '-r', pins[bot]).decode().splitlines()
            events = []
            for name in names:
                if name == 'state.json':
                    continue
                if name == 'forward.json' and bot == 'v12-icp-paper':
                    add(bot, name)
                    continue
                check(re.fullmatch('events/[0-9]+-[0-9]+[.]json', name), 'unexpected ledger file')
                events.extend(add(bot, name))
            metrics = reversal(d, events)
            start, end = d['start'], d['observed_until']
            idea = 'V12 Reversal nach bestätigten Kurskerzen'
            note = ('Der Jahrestest mit fünf Coins verlor nach Kosten auf Binance. '
                    'Den abweichenden Handelsplatz bei OKX beachten.' if bot.endswith('-5000')
                    else 'Weniger als 30 Abschlüsse. Das Korbergebnis ist kein Jahrestest dieses Einzelkontos.')
        gaps.append('Prüfstand vor einem möglichen Stopp. Laufenden Stand vor Abschaltung neu sichern.')
    artifacts(bot, args.artifacts, files, gaps)
    files['positions.json'] = encode(positions)
    files['metrics.json'] = encode(metrics)
    files['summary.md'] = (f'# {idea}\n\n{utc(start)} – {utc(end)}\n\n{note}\n\n'
                           f'Am Stichtag waren {len(positions)} Positionen offen. Keine fiktiven Schließungen.\n\n'
                           'Ergebnis in USDT\n\n```json\n' + json.dumps(metrics, ensure_ascii=False,
                           indent=2, sort_keys=True) + '\n```\n\n' + '\n'.join(gaps) + '\n').encode()
    return files, dict(schema=1, bot=bot, fromUTC=utc(start), toUTC=utc(end),
                       commits=used, openPositions=len(positions), gaps=gaps)


def record(data):
    return dict(bytes=len(data), sha256=digest(data))


def verify(folder, bot, expected=None):
    check(folder.is_dir() and not folder.is_symlink(), 'unsafe destination')
    entries = list(folder.rglob('*'))
    check(not any(f.is_symlink() for f in entries), 'symlink in archive')
    raw = (folder / 'manifest.json').read_bytes()
    check(not expected or raw == expected, 'different archive already exists')
    m = load(raw)
    check(m['bot'] == bot and m['schema'] == 1 and m['files'], 'wrong manifest')
    names = {p.relative_to(folder).as_posix() for p in entries if p.is_file()}
    check(names == set(m['files']) | {'manifest.json'}, 'archive inventory mismatch')
    for name, metadata in m['files'].items():
        check(record((folder / name).read_bytes()) == metadata, 'checksum mismatch')
    return digest(raw), m['gaps']


def create(folder, bot, files, meta):
    manifest = encode(dict(meta, files={path: record(data) for path, data in files.items()}))
    folder.parent.mkdir(parents=True, exist_ok=True)
    if not folder.exists():
        with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
            stage = Path(tmp) / 'new'
            for path, data in {**files, 'manifest.json': manifest}.items():
                target = stage / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            verify(stage, bot, manifest)
            stage.rename(folder)
    return verify(folder, bot, manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path('.'))
    parser.add_argument('--states', type=Path)
    parser.add_argument('--pins', type=Path, default=ROOT / 'pins.json')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path)
    parser.add_argument('--verify', action='store_true')
    parser.add_argument('--expect-manifest', help='SHA-256 recorded at creation for one --only bot')
    parser.add_argument('--only', choices=ARTIFACTS, action='append')
    args = parser.parse_args()
    if args.expect_manifest:
        check(args.verify and len(args.only or []) == 1, 'expected one bot to verify')
    for bot in args.only or ARTIFACTS:
        folder = args.output / 'archive' / 'paper-bots' / bot
        check(not any(p.is_symlink() for p in [folder, *folder.parents]), 'unsafe parent')
        if args.verify:
            sha, gaps = verify(folder, bot)
            check(not args.expect_manifest or args.expect_manifest == sha, 'manifest digest mismatch')
        else:
            sha, gaps = create(folder, bot, *build(bot, load(args.pins.read_bytes()), args))
        print(bot, sha, 'gaps', len(gaps), flush=True)


if __name__ == '__main__':
    main()
