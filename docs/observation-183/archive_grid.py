"""Private archive v2 only. Inspect timestamp sets without printing market data."""
from io import BytesIO
from pathlib import Path
import hashlib
import json
import math
import sys
import zipfile

PIN="0560c4c65e16016241fc2c87d78aea6ac1e5cbe657e108669fd4b2b17a975586"
FILES=("m193/ETH.json","m194/ALGO_bars.json")+tuple(
    "m195transfer/"+s+".json" for s in ("ADA","DOGE","SOL","XRP"))
START,STOP=1704067200000,1796083200000
EXPECTED=set(range(START,STOP,28800000))

def unique(pairs):
    d=dict(pairs)
    if len(d)!=len(pairs):
        raise ValueError("duplicate key")
    return d

def check(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("archive")
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PIN:
        raise ValueError("unknown archive")
    with zipfile.ZipFile(BytesIO(raw)) as z:
        for name in FILES:
            rates=json.loads(z.read(name),object_pairs_hook=unique)["rates"]
            if type(rates)!=dict or any(str(int(k))!=k or int(k)>=STOP or
                type(v) not in (int,float) or not math.isfinite(v) for k,v in rates.items()):
                raise ValueError("invalid rates")
            if {int(k) for k in rates if int(k)>=START}!=EXPECTED:
                raise ValueError("unexpected grid")
    return dict(instruments=len(FILES),events=len(FILES)*len(EXPECTED),state="LOCKED")

if __name__=="__main__":
    print(check(Path(sys.argv[1])))
