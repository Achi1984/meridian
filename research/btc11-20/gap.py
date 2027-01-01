from pathlib import Path

from hashlib import sha256
import subprocess
def extra(s):
    u=gap(s)
    p=Path("data")/(s+"-gap.zip")
    for suffix in ("",".CHECKSUM"):
        f=Path(str(p)+suffix)
        if not f.exists():
            subprocess.run(["curl","-fsSL","--max-time","30","--retry","1",u+suffix,"-o",str(f)],check=True)
    h=sha256(p.read_bytes()).hexdigest()
    if h!=Path(str(p)+".CHECKSUM").read_text().split()[0]:raise ValueError(u)
    return p,h+" "+u

def gap(s):
    return 'https://data.binance.vision/data/futures/um/daily/markPriceKlines/'+s+'USDT/5m/'+s+'USDT-5m-2026-06-29.zip'
