"""Inventory of frozen signal dates only, without modifying selection or pricing."""
import sys,json,hashlib,zipfile,tempfile
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
src=ROOT/'raw105/verification-183'
sys.path.insert(0,str(src))
import rotation
def count(path):
    with path.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    if digest!='0560c4c65e16016241fc2c87d78aea6ac1e5cbe657e108669fd4b2b17a975586':
        raise ValueError('archive')
    with tempfile.TemporaryDirectory() as tmp,zipfile.ZipFile(path) as a:
        a.extractall(tmp)
        dates=[t for early in [True,False] for t,*_ in rotation.rotation(Path(tmp),early)]
        if len(set(dates))!=len(dates) or max(dates)>=1796083200000:raise ValueError('time')
        return dict(sorted(Counter(datetime.fromtimestamp(t/1000,timezone.utc).year for t in dates).items()))
if __name__=='__main__':print(json.dumps(count(Path(sys.argv[1]))))
