import json,sys
from pathlib import Path
src,retry,target=map(Path,sys.argv[1:])
target.mkdir(exist_ok=True)
def read(folder):
    for i in range(8):
        with (folder/f'ok{i}.jsonl').open() as f:
            yield from map(json.loads,f)
updates={r['coin']:r for r in read(retry)}
for i in range(8):
    with (src/f'ok{i}.jsonl').open() as f,(target/f'ok{i}.jsonl').open('w') as out:
        for x in map(json.loads,f):
            if x['coin'] in updates:
                assert not x['bars']
                x=updates.pop(x['coin'])
            print(json.dumps(x,separators=(',',':')),file=out)
assert not updates
