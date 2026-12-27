"""One private read-only audit, never writes market inputs or individual executions to stdout."""
import json
from contextlib import redirect_stdout
from pathlib import Path
import sys
import adapter
import reconcile

def local_checker(name, expected_hash):
    raw=adapter.pinned(adapter.HERE/name,expected_hash)
    namespace={'__name__':'offline_check','__file__':str(adapter.HERE/name)}
    exec(compile(raw,name,'exec'),namespace)
    return namespace['verify']

def run(path,code):
    claude=local_checker('claude_raw.py','9ac87b3cd8e45533fa1ca00936fc4212d6c52a3a9e2fdfbe01bf817823fcbaba')
    copilot=local_checker('copilot_ledger.py','3cee8400d86b4442801e9a9dcf61a2206cb0984970f231270fc2647b2b88fdd3')
    with adapter.archive(path) as root:
        integrity=claude(root)
        adapter.require(integrity==dict(files=577,candles=511200,funding=15975),'Claude totals')
        rows=reconcile.run(root,code,copilot)
        return {'raw':integrity,'windows':rows,'release':False}

if __name__=='__main__':
    if len(sys.argv)!=3: raise SystemExit('run_private.py ARCHIVE_V2 ORIGINAL_PYTHON_SOURCES')
    with redirect_stdout(sys.stderr):
        result=run(*map(Path,sys.argv[1:]))
    print(json.dumps(result,allow_nan=False,indent=2))
