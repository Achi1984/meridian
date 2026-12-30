"""Read only pinned public simulation blobs. Never export private dashboard files."""
import base64
import json
import os
from pathlib import Path
import subprocess
from legacy import FILES


def api(endpoint):
    repo=os.environ['GITHUB_REPOSITORY']
    return json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/git/{endpoint}'],timeout=20))


def fetch(branch, paths):
    result={}
    try:
        tree=api(f'trees/{branch}?recursive=1')
        if tree.get('truncated'):
            return result
        files={item['path']:item for item in tree['tree'] if item['type']=='blob'}
        for path in paths:
            item=files.get(path)
            if not item or item['size']>8*1024*1024:
                continue
            blob=api('blobs/'+item['sha'])
            if blob['sha']==item['sha'] and blob['encoding']=='base64':
                result[path]=dict(raw=base64.b64decode(blob['content']).decode(),blob_sha=item['sha'])
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError):
        print(f'::warning::Incomplete research inputs for {branch}')
    return result


if __name__=='__main__':
    source = fetch('paper-dashboard-data',FILES)
    trades = fetch('v12-data',['output/trades.json'])
    depth = Path('original/depth.json')
    receipt = None
    if depth.exists():
        sha=subprocess.check_output(['git','-C','original','rev-parse','HEAD:depth.json'],text=True).strip()
        receipt=dict(raw=depth.read_bytes().decode(),blob_sha=sha)
    Path('extras.json').write_text(json.dumps(dict(legacy=source,history=trades.get('output/trades.json'),
                                                 depth=receipt)))
