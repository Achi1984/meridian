"""Static sign-off assertions. Never imports the frozen trading model."""
from pathlib import Path
import hashlib,json
root=Path(__file__).resolve().parents[1]/'raw105'
f=root/'freeze-183'
def pinned(p,h):
    if p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise ValueError(p.name)
def audit():
    pinned(f/'freeze.json','839b9264ba5d11698433c5faf2b667fe0f015256952c5dddc0fb204315aa4dde')
    s=json.loads((f/'freeze.json').read_text())
    m=f/'source_files.sha256'
    pinned(m,s['source_manifest_sha256'])
    names=set()
    for row in m.read_text().splitlines():
        h,name=row.split()
        if Path(name).name!=name or name in names:raise ValueError('manifest')
        names.add(name)
        pinned(root/'src'/name,h)
    if len(names)!=50 or s['state']!='LOCKED' or s['owner_approval'] is not None:raise ValueError('lock')
    for k in ('ingest','orders','interim_performance','parameter_selection','confirmatory'):
        if s[k] is not False:raise ValueError(k)
    return dict(strategy=s['strategy'],pinned_files=len(names),source=s['source_commit'],state=s['state'],
                attempts=s['K'],required_days=s['required_days'],technical_only=s['technical_checks_vienna'],
                evaluation=s['sole_evaluation_vienna'],authorized=False)
if __name__=='__main__':print(json.dumps(audit(),indent=2))
