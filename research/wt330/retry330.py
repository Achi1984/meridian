"""Recheck the exact missing hours through the versioned download endpoint."""
import fetch330 as api
import sys,json
from pathlib import Path
if __name__=='__main__':
    s=sys.argv[1]
    api.BASE=api.BASE.replace('/download?','/v1/download?')
    attempts=api.fetch(s,json.loads(Path('missing.json').read_text())[s])
    Path(s+'retry.json').write_text(json.dumps(attempts))
