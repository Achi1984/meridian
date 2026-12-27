"""Extract only daily closes from archived BTCUSDT data. No network."""
from datetime import date,timedelta,datetime,timezone
from pathlib import Path
import csv,hashlib,io,zipfile,sys,math

def build(root):
    series={}
    old=root/'btc200/btc_4h_data_2018_to_2025.csv'
    if hashlib.sha256(old.read_bytes()).hexdigest()!='f133d6fec320911b919ef0d7064cced9e2579a641ac98dcf5b9eb4af4b3fcbe8':
        raise ValueError('warmup')
    with old.open() as f:
        for r in csv.DictReader(f):
            t=r['Open time'].strip()
            if '2021-07-13'<=t<'2021-12' and t[11:16]=='20:00':
                series[t[:10]]=float(r['Close'])
    for y in range(2021,2027):
        for m in range(1,13):
            key=f'{y}-{m:02}'
            if not '2021-11'<=key<='2026-11':
                continue
            folder='m19205' if y<2024 else 'm193/cache'
            path=root/folder/f'spot-BTCUSDT-15m-{key}.zip'
            data=path.read_bytes()
            if hashlib.sha256(data).hexdigest()!=Path(str(path)+'.CHECKSUM').read_text().split()[0]:
                raise ValueError(key)
            seen=set()
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for r in csv.reader(z.read(z.namelist()[0]).decode().splitlines()):
                    a=int(r[0])
                    k=1000 if a>=10**15 else 1
                    if a%(86400000*k)!=85500000*k:
                        continue
                    d=datetime.fromtimestamp(a/(1000*k),timezone.utc).date().isoformat()
                    c=float(r[4])
                    if d in seen or d[:7]!=key or int(r[6])+1!=a+900000*k or not 0<c<math.inf:
                        raise ValueError(d)
                    if d in series and c!=series[d]:
                        raise ValueError('overlap')
                    seen.add(d)
                    series[d]=c
    d=date(2021,7,13)
    while d<=date(2026,11,30):
        yield d,series[d.isoformat()]
        d+=timedelta(days=1)

if __name__=='__main__':
    csv.writer(sys.stdout,lineterminator='\n').writerows(build(Path(sys.argv[1])))
