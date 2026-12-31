"""Public BTC entry experiment snapshots. Both workflows remain untouched."""
import argparse
import io
import json
import subprocess
import tempfile
import zipfile
from pathlib import Path

from archive import HASH, create, digest, encode, git, load, public, utc, verify
from evidence import check, stats

MAIN = '5f77d696ba6cd245765d3b8f6d72b233de06920b'
DATA = 'bb7e6796032b8518ccc7fa0f5462fa855d70a76e'
FROZEN = 'a4bbe38d2c28fe56760864f7a67b5aff158de9d9'
ACCOUNTING = 'b46713cee405d06be7dc52ab62c5e28075b136c6'
ENTRY = 'btc-entry-quartile-forward'
DIRECTION = 'btc-direction-forward'
HOUR = 3600000
WORKFLOWS = {ENTRY: 'btc-entry-forward.yml', DIRECTION: 'btc-direction-forward.yml'}
ANNUAL = dict(workflow='btc-entry-quartile.yml', name='btc-entry-frozen-input',
              file='btc-entry-input.json', run=48570044855, artifact=16417230863,
              extractedSHA256='85295953cbec960298b161ce6428627544effc701480cfaea9a139d5014cc691',
              zipSHA256='f08058d836522e42e3713abe64247d220d3c3a2ecc86bd1d39db1fe05bcde1e0',
              replaySHA256='72f992e5b7bf503686f5cc45c9636af35e371f428b5237d66ad5737711296ef0',
              originalNetUSDT=-81.65, quartileNetUSDT=-26.93, year=2025)


def verify_annual(archive, replay):
    check(digest(archive) == ANNUAL['zipSHA256'] and digest(replay) == ANNUAL['replaySHA256'],
          'unverified historical study')
    with zipfile.ZipFile(io.BytesIO(archive)) as src:
        check(src.namelist() == [ANNUAL['file']], 'unexpected study input')
        raw = src.read(ANNUAL['file'])
    source, result = load(raw), load(replay)
    check(digest(raw) == result['inputSHA256'] == ANNUAL['extractedSHA256']
          and result['candles'] == len(source['candles']) == 16776
          and result['fundingReceipts'] == len(source['funding']) == 2007
          and result['instrument'] == source['instrument'] == 'BTC-USDT-SWAP', 'study mismatch')
    book = result['periods']['2025']['normal']['groups']
    for name, count, value in [('original', 110, 'originalNetUSDT'), ('standalone', 75, 'quartileNetUSDT')]:
        check(book[name]['closed'] == count and book[name]['open'] == 0
              and round(book[name]['totalNet'], 2) == ANNUAL[value], 'result mismatch')
    return {'annual/btc-entry-frozen-input.zip': archive,
            'annual/btc-entry-result.json': replay, 'annual/reference.json': encode(ANNUAL)}


def receipt(value):
    return digest(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode())


def verify_balance(account, trades, *, checkpoint=False):
    # A running book may have a final marked lot. Never count that lot as realized.
    opened = [x for x in trades if x['exitAt'] is None]
    closed = [x for x in trades if x['exitAt'] is not None]
    mark = 0
    if opened:
        check(checkpoint and len(opened) == 1 and opened[0] is trades[-1]
              and opened[0]['side'] in (-1, 1) and account['openSide'] == opened[0]['side']
              and opened[0]['lot']['qty'] > 0 and opened[0]['lot']['entry'] > 0, 'unverified open lot')
        mark = opened[0]['netUSDT']
    else:
        check(not account['openSide'], 'missing open lot')
    metrics = stats([x['netUSDT'] for x in closed])
    check(mark == account['openNetUSDT'] and account['fundingVerified']
          and not account['unverifiedFundingHours'] and all(x['exitAt'] for x in closed)
          and metrics['closed'] == account['closed']
          and abs(metrics['realizedUSDT'] - account['realizedNetUSDT']) < 1e-8
          and abs(metrics['realizedUSDT'] + mark + 1000 - account['equityUSDT']) < 1e-8, 'book mismatch')
    return metrics


def check_books(entry, direction, *, checkpoint=False):
    terms = {key: entry[key] for key in ('version', 'announcedAt', 'start', 'end', 'rules')}
    t = direction['terms']
    check(receipt(terms) == entry['announcementDigest'] == t['sourceAnnouncement']
          and receipt(t) == direction['announcementDigest'] and t['engine'] == entry['rules']['engine'] == FROZEN
          and t['end'] == entry['end'] and entry['start'] < t['start']
          and entry['through'] == direction['through']
          and not entry['gaps'] and not direction['sourceGaps'], 'unproven rules or period')
    for d, meta in [(entry, terms), (direction, t)]:
        check(meta['announcedAt'] <= d['proof']['observedAt'] < meta['start']
              and not d['pendingHours'] and d['coveredHours'] * HOUR == d['through'] - meta['start']
              and not d['superseded'], 'incomplete timeline')
    check([k[0] for k in entry['candles']] == list(range(entry['start'] - 720 * HOUR,
                                                          entry['through'], HOUR)), 'bad candle sequence')
    rates = dict(entry['funding'])
    check(len(rates) == len(entry['funding']) and all(due in rates for _, due in entry['fundingSchedules']
          if entry['start'] <= due < entry['through']), 'missing funding')
    first = entry['start']
    check(direction['sourceReceipts'] == [x['receiptDigest'] for x in entry['batches']],
          'source receipts differ')
    for batch in entry['batches']:
        end = batch['through']
        a = 0 if first == entry['start'] else 720 + (first - entry['start']) // HOUR
        b = 720 + (end - entry['start']) // HOUR
        funding = sorted((ts, rate) for ts, rate in rates.items() if first <= ts < end)
        check(batch['first'] == first and end > first
              and receipt([entry['candles'][a:b], funding]) == batch['receiptDigest'], 'bad candle receipt')
        first = end
    check(first == entry['through'] and direction['sourceLifetime']['accounts'] == entry['accounts'],
          'source lifetime mismatch')
    sub = entry['episodes']
    check(not sub['additional'] and not sub['displaced'], 'different study, recheck matching')
    for arm, episodes in [('original', sub['passed'] + sub['rejected']), ('quartile', sub['passed'])]:
        trades = direction['trades'][arm]
        check(entry['accounts'][arm] == direction['matchedAccounts'][arm]
              and [(x['entryAt'], x['exitAt'], x['side'], x['net']) for x in sorted(
                   episodes, key=lambda x: x['entryAt'])] ==
              [(x['entryAt'], x['exitAt'], x['side'], x['netUSDT']) for x in trades],
              'source and control differ')
    result = {}
    for arm, trades in direction['trades'].items():
        account = direction['matchedAccounts'][arm]
        metrics = verify_balance(account, trades, checkpoint=checkpoint)
        result[arm] = metrics
    check(direction['trades']['directional'] == direction['trades']['original'], 'cohort changed')
    return result


def pack_history(repo, bot, final):
    # A self-contained Git pack contains only the exact report blobs. No commit trees or identities.
    path = bot + '.json'
    refs = []
    for line in git(repo, 'log', '--format=%H', '--no-abbrev', '--raw', DATA, '--', path).decode().splitlines():
        if HASH.fullmatch(line):
            revision = line
        if line.startswith(':'):
            _, mode, _, oid, status, filename = line.split()
            check(mode == '100644' and status in ('A', 'M') and path == filename, 'abnormal history')
            refs.append((revision, oid))
    refs.reverse()
    check(refs[0][0] == final['proof']['commit'], 'missing announcement commit')
    ids = b''.join(oid.encode() + b'\n' for _, oid in refs)
    pack = subprocess.check_output(['git', '--no-replace-objects', '-C', str(repo), 'pack-objects',
                                    '--threads=1', '--window=10', '--depth=50', '--no-reuse-delta',
                                    '--no-reuse-object', '--compression=6', '--stdout'], input=ids)
    with tempfile.TemporaryDirectory() as tmp:
        git('.', 'init', '--bare', '-q', tmp)
        subprocess.check_output(['git', '-C', tmp, 'index-pack', '--stdin'], input=pack)
        data = io.BytesIO(subprocess.check_output(['git', '-C', tmp, 'cat-file', '--batch'], input=ids))
    records, decisions, observed = [], {}, set()
    for commit, oid in refs:
        actual, kind, size = data.readline().decode().split()
        check(actual == oid and kind == 'blob' and int(size) < 1024 * 1024, 'wrong blob')
        raw = data.read(int(size))
        check(data.read(1) == b'\n', 'truncated blob')
        state = load(raw)
        check(state['announcementDigest'] == final['announcementDigest'], 'cohort changed')
        ts = state['through']
        observed.add(ts)
        if state.get('latestDecision'):
            decisions[ts] = state['latestDecision']
        records.append(dict(commit=commit, blob=oid, sha256=digest(raw), bytes=len(raw), through=ts))
    check(state == final and len(observed) == final['coveredHours'] + 1, 'missing checkpoint')
    files = {'history/reports.pack': pack, 'history/index.json': encode(records)}
    if bot == ENTRY:
        check(len(decisions) == final['coveredHours'], 'incomplete hourly decisions')
        files['decisions.json'] = encode([decisions[t] for t in sorted(decisions)])
    else:
        files['decisions.json'] = encode(final['candidates'])
    return files


def build(repo, db, bot, entry, direction, stats_by_arm, annual):
    is_entry = bot == ENTRY
    d = entry if is_entry else direction
    files = pack_history(repo, bot, d)
    commits = {'main': MAIN, 'paper-dashboard-data': DATA, 'engine': FROZEN}
    engine = ['btc_compound_paper', 'btc_entry_quartile', 'btc_dca_replay', 'btc_transition_windows',
              'btc_regime_hybrid', 'okx_rejection_paper']
    if is_entry:
        engine.extend(['btc_dca_source', 'btc_regime_year_stress', 'btc_long_breakeven', 'btc_long_attribution'])
    for name in engine:
        path = 'scripts/research/' + name + '.py'
        files['rules/engine/' + path] = git(db, 'cat-file', 'blob', FROZEN + ':' + path)
    from_main = ['.github/workflows/' + WORKFLOWS[bot], 'research/BTC-ENTRY-QUARTILE.md']
    if is_entry:
        from_main.extend(['scripts/research/btc_entry_forward.py', '.github/workflows/btc-entry-quartile.yml'])
    else:
        from_main.append('scripts/research/btc_direction_forward.py')
        commits['accounting'] = ACCOUNTING
        path = 'scripts/research/btc_entry_forward.py'
        files['rules/accounting/' + path] = git(db, 'cat-file', 'blob', ACCOUNTING + ':' + path)
    for path in from_main:
        files['rules/main/' + path] = git(repo, 'cat-file', 'blob', MAIN + ':' + path)
    for path, data in files.items():
        if path.startswith('rules/'):
            public(data)
    for src in ([ENTRY] if is_entry else [ENTRY, DIRECTION]):
        path = src + '.json'
        files['source/paper-dashboard-data/' + path] = git(repo, 'cat-file', 'blob', DATA + ':' + path)
    start = entry['start'] if is_entry else direction['terms']['start']
    metrics = {k: v for k, v in stats_by_arm.items() if (k != 'directional') == is_entry}
    files['metrics.json'] = encode(metrics)
    files['positions.json'] = encode([])
    gaps = ['Laufender Prüfstand. Vor einem Stopp letzten Stand und Nutzer der Kursdaten prüfen.']
    if is_entry:
        files.update(annual)
        title = 'BTC · Bestätigung im äußeren Quartil'
        note = ('Nachrechnung mit unverändertem btc_entry_quartile.py und dem eingefrorenen '
                'Artefakt 16417230863. Im Jahr 2025 verlor das Original 81,65 USDT und die Quartilregel 26,93 USDT nach Kosten. '
                'Damit erfüllen beide das Jahreskriterium. Januar bis Oktober 2026 war die Quartilregel '
                'positiv, bei doppelten Kosten negativ. Ausführungskosten und Einzelgewinner getrennt prüfen. '
                'Der stündliche Lauf liefert zugleich Kurs- und Funding-Belege an Directional und stößt '
                'den Dashboard-Audit an. Die Datenerfassung muss erhalten bleiben.')
    else:
        title = 'BTC · Richtung des Vorstundenschlusses'
        note = ('Der dritte Filter verlangt einen Schlusskurs in Signalrichtung. Die unabhängigen '
                'Vergleichskonten starten drei Stunden später als die Quelle, mit bisher denselben '
                'Abschlüssen wie dort. Auch Directional und Original haben bislang identische Trades. '
                'Keine Mehrfachzählung. Bei Kurslücken können die Regeln abweichen. '
                'Sechs Abschlüsse belegen keinen eigenen Mehrwert. Kein negatives Jahresergebnis '
                'der dritten Regel belegt. Keine Stoppgrundlage für Directional.')
    result = '\n'.join(f'- {k} · {v["closed"]} Abschlüsse, {v["realizedUSDT"]:+.2f} USDT, '
                       f'Profitfaktor {v["profitFactor"]:.3f}' for k, v in metrics.items())
    files['summary.md'] = (f'# {title}\n\n{utc(start)} – {utc(d["through"])}\n\n'
                           f'{note}\n\n{result}\n\nKeine offene Position.\n\n' + '\n'.join(gaps) + '\n').encode()
    return files, dict(schema=1, bot=bot, fromUTC=utc(start), toUTC=utc(d['through']),
                       commits=commits, openPositions=0, gaps=gaps)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path('.'))
    parser.add_argument('--rules', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--annual-zip', type=Path)
    parser.add_argument('--annual-result', type=Path)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if not args.verify:
        entry, direction = [load(git(args.repo, 'cat-file', 'blob', DATA + ':' + bot + '.json'))
                            for bot in (ENTRY, DIRECTION)]
        results = check_books(entry, direction)
        check(args.annual_zip and args.annual_result, 'supply verified archive and unmodified replay')
        annual = verify_annual(args.annual_zip.read_bytes(), args.annual_result.read_bytes())
    for bot in WORKFLOWS:
        folder = args.output / 'archive' / 'paper-bots' / bot / 'core'
        check(not any(p.is_symlink() for p in [folder, *folder.parents]), 'unsafe parent')
        if args.verify:
            sha, gaps = verify(folder, bot)
            if bot == ENTRY:
                verify_annual((folder / 'annual/btc-entry-frozen-input.zip').read_bytes(),
                              (folder / 'annual/btc-entry-result.json').read_bytes())
        else:
            inputs = build(args.repo, args.rules or args.repo, bot, entry, direction, results, annual)
            sha, gaps = create(folder, bot, *inputs)
        print(bot, sha, 'gaps', len(gaps), flush=True)


if __name__ == '__main__':
    main()
