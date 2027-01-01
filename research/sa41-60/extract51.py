"""Public ALGO-only subset of the pinned Actions artifacts."""
from pathlib import Path
from hashlib import sha256
import zipfile,json
runs={53117040870:18392761068,53118273564:18392931757,53119482258:18393367006,
      53118136742:18392911610,53119337953:18392584846}
out=[]
for run,artifact in runs.items():
    p=Path(f'ts{run}.zip' if artifact in (18393367006,18392761068,18392931757) else f'{artifact}.zip')
    row=dict(run=run,artifact=artifact,sha256=sha256(p.read_bytes()).hexdigest())
    with zipfile.ZipFile(p) as z:
        if 'sample.json' in z.namelist():
            d=json.loads(z.read('sample.json'))
            row.update(slot=d['slot'],raw=d['observations']['ALGO-USDT-SWAP']['raw'])
        else:
            row.update(previous=z.read('previous').decode().strip(),state=json.loads(z.read('state.json')),
                       events=json.loads(z.read('events.json')))
    out.append(row)
Path('sources51.json').write_text(json.dumps(out,indent=1)+'\n')
