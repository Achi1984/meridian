"""Read public paper snapshots from the current repository via GitHub CLI."""
import base64
import json
import os
from pathlib import Path
import subprocess
from accounts import BRANCHES


def collect():
    repo = os.environ['GITHUB_REPOSITORY']
    bundle = {}
    for branch in (*BRANCHES, 'v12-market126'):
        path = 'barometer.json' if branch == 'v12-market126' else 'state.json'
        try:
            if branch == 'v12-maker108':
                raw = Path('original/state.json').read_bytes()
                sha = subprocess.check_output(['git','-C','original','rev-parse','HEAD:state.json'],
                                              text=True).strip()
            else:
                data = json.loads(subprocess.check_output(
                    ['gh','api',f'repos/{repo}/contents/{path}?ref={branch}'],timeout=20))
                raw = base64.b64decode(data['content'])
                sha = data['sha']
            bundle[branch] = dict(raw=raw.decode(),blob_sha=sha)
        except (OSError,ValueError,KeyError,subprocess.SubprocessError):
            print(f'::warning::Missing input {branch}')
    if not bundle:
        raise ValueError('no snapshots')
    events = []
    for path in sorted(Path('original/events').glob('*.json')):
        events.extend(r for r in json.loads(path.read_bytes()) if r.get('action')=='blocked')
    return dict(bundle=bundle, events=events)


if __name__ == '__main__':
    Path('inputs.json').write_text(json.dumps(collect()))
