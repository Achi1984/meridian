"""Offline recovery of V12.136 inputs from public, digest-pinned Winners ZIPs."""
import gzip
import io
import zipfile
from archive import HASH, LIMIT, check, digest, load, public
from maker_review import snapshot

LAYOUT = {'Dashboard.md', 'base', 'maker136-evidence.json.gz', 'maker136.json',
          'portfolio.json', 'report.json'}


def validate_zip(raw, expected):
    check(len(raw) <= LIMIT and expected == 'sha256:' + digest(raw)
          and raw.startswith(b'PK\x03\x04') and raw[-22:-18] == b'PK\x05\x06', 'archive mismatch')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        info = z.infolist()
        check(not z.comment and len(info) == len(LAYOUT) and set(z.namelist()) == LAYOUT
              and sum(m.file_size for m in info) <= LIMIT and
              all(not m.comment and m.external_attr >> 28 != 10 and not m.flag_bits & 1
                  for m in info), 'unexpected archive layout')
        check(HASH.fullmatch(public(z.read('base')).strip()), 'bad source')
        public(z.read('Dashboard.md'))
        report = load(z.read('report.json'))
        check(report['mode'] == 'read_only_paper_snapshot', 'wrong mode')
        check(load(z.read('portfolio.json'))['version'] == 'V12.145', 'wrong portfolio')
        state = load(z.read('maker136.json'))
        with gzip.GzipFile(fileobj=io.BytesIO(z.read('maker136-evidence.json.gz'))) as stream:
            data = stream.read(LIMIT+1)
        check(len(data) <= LIMIT and digest(data) == state['evidence_sha256'],
              'unbound shadow evidence')
        evidence = load(data)
        check(state['source'] == evidence['source'] == 'independent_shadow'
              and state['version'] == 'V12.136', 'wrong strategy')
        opened = snapshot(state['engine'])
        return dict(closed=state['engine']['closed'], open=len(opened),
                    evidence_sha256=digest(data), base=z.read('base').decode().strip())


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('file', type=Path)
    args.add_argument('github_digest')
    request = args.parse_args()
    check(request.file.stat().st_size <= LIMIT, 'oversize')
    print(validate_zip(request.file.read_bytes(), request.github_digest))
