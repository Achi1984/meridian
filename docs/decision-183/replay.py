"""Reproduce the previous audit only. Requires exact private archive, no other input."""
import csv, hashlib, subprocess, sys, tempfile, zipfile
from pathlib import Path
from decimal import Decimal
from io import StringIO

BASE = Path(__file__).resolve().parent
PINS = {
 'm19183.py':'9b397ec8e14d42e3c4478ef347863933ab949200ff2a3482b622f099f3efdb22',
 'scores195.csv':'04c4a292c518f31772775309a63e2be77d5402554e4cb6453cdc817cf29942e1',
 'archive':'0560c4c65e16016241fc2c87d78aea6ac1e5cbe657e108669fd4b2b17a975586',
 'result':'f97e526633052560a49f40716dfec6e2b6a71410b71f0d587e9644833c1495fb',
}

def verified(data,key):
    if hashlib.sha256(data).hexdigest()!=PINS[key]:
        raise ValueError('digest: '+key)
    return data

def compare(output,scores):
    rows = {(r['venue'],r['bp']):r for r in csv.DictReader(StringIO(scores))
        if r['mode']=='183' and (r['venue'],r['period']) in
        {('early','2022-23'),('OKX','2024-26')}}
    expected = {(v,b) for v in ['early','OKX'] for b in ['7','14']}
    for line in output.splitlines():
        if line.startswith(('early ','OKX ')):
            v,b,a,r,x,*_=line.split()
            ref=rows[v,b]
            expected.remove((v,b))
            if int(a)+int(r)!=int(ref['n']) or abs(Decimal(x)-Decimal(ref['net']))>Decimal('0.000001'):
                raise ValueError('different ledger')
    if expected: raise ValueError('missing rows')

def run(path):
    verified((BASE/'m19183.py').read_bytes(),'m19183.py')
    scores=verified((BASE/'scores195.csv').read_bytes(),'scores195.csv').decode()
    with tempfile.TemporaryDirectory() as root:
        import io
        with zipfile.ZipFile(io.BytesIO(verified(path.read_bytes(),'archive'))) as archive:
            archive.extractall(root)
        result=subprocess.check_output([sys.executable,'-I',str(BASE/'m19183.py'),root])
        compare(result.decode(),scores)
        verified(result,'result')
        sys.stdout.buffer.write(result)

if __name__=='__main__': run(Path(sys.argv[1]))
