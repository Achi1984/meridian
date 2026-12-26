"""Reproduce the 76 supplementary public files. Offline verification by default."""
import hashlib
from pathlib import Path
import re
import subprocess
import sys
from history import guard


def verify(root,download=False):
    guard()
    folder=root/'m19170'
    if download:
        folder.mkdir(exist_ok=True)
    for line in Path(__file__).with_suffix('.sha256').read_text().splitlines():
        digest,name=line.split()
        monthly=re.fullmatch(r'perp-((?:BTC|ETH)USDT)-15m-202[23]-[01][0-9]\.zip',name)
        daily=re.fullmatch(r'([A-Z0-9]+USDT)-metrics-2026-(?:10|11|12)-[0-3][0-9]\.zip',name)
        if monthly:
            remote=name[5:]
            suffix=f'monthly/klines/{monthly[1]}/15m/{remote}'
            check=folder/(name+'.CHECKSUM')
        elif daily:
            remote=name
            suffix=f'daily/metrics/{daily[1]}/{remote}'
            check=(folder/name).with_suffix('.sha256')
        else:
            raise ValueError('unsupported file')
        target=folder/name
        if download and not target.exists():
            guard()
            data=subprocess.check_output(['curl','-fsSL','--max-time','45','--retry','2',
                 'https://data.binance.vision/data/futures/um/'+suffix])
            if hashlib.sha256(data).hexdigest()!=digest:
                raise ValueError(name)
            with target.open('xb') as f:
                f.write(data)
        if hashlib.sha256(target.read_bytes()).hexdigest()!=digest:
            raise ValueError(name)
        if download and not check.exists():
            with check.open('x') as f:
                f.write(digest+'  '+remote+'\n')
        if check.read_text().split()[0]!=digest:
            raise ValueError('checksum drift')


if __name__=='__main__':
    verify(Path(sys.argv[1]),sys.argv[2:]==['--download'])
