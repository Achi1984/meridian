"""Reproduce the tracked derived results without overwriting evidence."""
import csv,json
from pathlib import Path
import validate

def check():
    files=json.loads(Path('hours.json').read_text())
    with open('hours.csv') as f:
        rows=list(csv.DictReader(f))
    assert len(files)==len(rows)==192
    assert all(files[str(i)][0]==row['parquet_sha256'] for i,row in enumerate(rows))
    inputs=json.loads(Path('inputs.json').read_text())
    expected=json.loads(Path('archives.json').read_text())
    for key,digest in expected.items():
        assert inputs['sources'].get(key)==digest, key
    actual=validate.main()
    assert actual==json.loads(Path('results.json').read_text())
    print('192 hours, market hashes and trade paths verified')

if __name__=='__main__':check()
