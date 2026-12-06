"""Fetch bounded, read-only artifacts from the fixed Solana paper workflow."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlencode

MAX_RUNS = 24
MAX_ZIP = 2_000_000
WORKFLOW = 'launch-liquidity-paper.yml'


def collect(out):
    repo = os.environ['GITHUB_REPOSITORY']
    def fetch(path, **params):
        url = f'repos/{repo}/actions/{path}'
        if params:
            url += '?'+urlencode(params)
        return subprocess.check_output(['gh', 'api', url], timeout=30)

    def metadata(path, **params):
        return json.loads(fetch(path, **params))

    workflow_id = metadata(f'workflows/{WORKFLOW}')['id']
    anchor = os.environ.get('COHORT_RUN_ID')
    query = dict(branch='main', per_page=MAX_RUNS)
    current = None
    if anchor:
        current = metadata(f'runs/{int(anchor)}')
        if current['workflow_id'] != workflow_id or current['head_branch'] != 'main':
            raise ValueError('unexpected source workflow')
        query['created'] = '<='+current['created_at']
    runs = metadata(f'workflows/{workflow_id}/runs', **query)['workflow_runs']
    if current:
        runs = [current] + [r for r in runs if r['id'] != current['id']]
    out.mkdir(exist_ok=True, parents=True)
    records = []
    for r in runs[:MAX_RUNS]:
        attempt, run_id = r['run_attempt'], r['id']
        record = dict(runId=run_id, attempt=attempt, priorAttemptsExcluded=attempt-1,
                      createdAt=r['created_at'], commit=r['head_sha'], url=r['html_url'],
                      trigger=r['event'], current=bool(current and current['id']==run_id))
        records.append(record)
        if (r['workflow_id'] != workflow_id or r['head_branch'] != 'main'
                or r['head_repository']['full_name'].lower() != repo.lower()
                or r['event'] not in ('push', 'schedule', 'workflow_dispatch')):
            record['sourceStatus'] = 'outsideCohortScope'
            continue
        if r['conclusion'] != 'success':
            record['sourceStatus'] = r['conclusion'] or r['status']
            continue
        target = f'liquidity-paper-{run_id}-{attempt}'
        artifacts = metadata(f'runs/{run_id}/artifacts', name=target)['artifacts']
        matching = [a for a in artifacts if a['name'] == target and not a['expired']]
        if len(matching) != 1:
            record['sourceStatus'] = 'artifactUnavailable'
            continue
        artifact = matching[0]
        if not (0 < artifact['size_in_bytes'] <= MAX_ZIP):
            record['sourceStatus'] = 'unexpectedArtifactSize'
            continue
        data = fetch(f"artifacts/{artifact['id']}/zip")
        digest = 'sha256:'+hashlib.sha256(data).hexdigest()
        if len(data) != artifact['size_in_bytes'] or artifact.get('digest') not in (None, digest):
            record['sourceStatus'] = 'artifactIntegrityFailure'
            continue
        name = f'{run_id}-{attempt}.zip'
        (out/name).write_bytes(data)
        record.update(input=name, artifactId=artifact['id'], digest=digest)
    (out/'sources.json').write_text(json.dumps(records, indent=2)+'\n')


if __name__ == '__main__':
    collect(Path(sys.argv[1]))
