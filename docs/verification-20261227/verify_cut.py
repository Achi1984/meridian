"""Offline byte comparison of a private cut with its fixed manifest, no strategy imports."""
from pathlib import Path
import json, hashlib, sys


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def verify(root):
    root=root.resolve()
    summary=json.loads(Path(__file__).with_name('archive_manifest.json').read_text())
    path=root/'archive_manifest.json'
    if path.is_symlink() or digest(path)!=summary['full_manifest_sha256']:
        raise ValueError('manifest')
    full=json.loads(path.read_text())
    if full['cutoff_exclusive_ms']!=1796083200000 or full['timezone']!='UTC':
        raise ValueError('cutoff')
    paths={'archive_manifest.json'}
    for item in full['files']:
        name=item['source']
        p=root/name
        if not p.resolve().is_relative_to(root) or name in paths or p.is_symlink():
            raise ValueError(name)
        if not (0<item['first_ms']<=item['last_ms']<1796083200000 and item['rows']>0
                and digest(p)==item['extract_sha256']):
            raise ValueError(name)
        paths.add(name)
        if name.endswith('.zip'):
            side=p.with_suffix('.sha256') if p.name.startswith('metrics-') else Path(str(p)+'.CHECKSUM')
            if side.is_symlink() or side.read_text().split()[0]!=item['sha256']:
                raise ValueError(name)
            paths.add(side.relative_to(root).as_posix())
    if len(full['files'])!=summary['total_files'] or paths!={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}:
        raise ValueError('coverage')
    return len(full['files'])


if __name__=='__main__':
    print(verify(Path(sys.argv[1])), 'extracts match. Partial archive, no release.')
