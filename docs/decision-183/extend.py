"""Inventory of tested definitions. No imports from trading code or use of returns."""
import hashlib, csv, io, sys
from pathlib import Path
from count import build, C

PINS={
  "m23101/accounts.csv": [
    "research/m23101/accounts.csv",
    "3effd5008274b359e7895372f631e319c8ac316e",
    "c7b4449b92e25334beaf84cafbf08c385be5ee69d376da8a953eeb08a1dcb935"
  ],
  "m23151/accounts.csv": [
    "research/m23151/accounts.csv",
    "919c958b9ff19d2d19cb7eddda55ae522541305b",
    "7895aef371c71e5463e0b214bd770a3ca367bebbd635994175043fc0a681b84c"
  ],
  "m2351/accounts.csv": [
    "research/m2351/accounts.csv",
    "dcffdaca29386dcaea02ee02d16c446c66a622db",
    "15c4c728f65badf8cb935f900c0ccbb1d58af4a55492fee593d767f6f6e1ae2a"
  ],
  "m23/variants.csv": [
    "research/m23/variants.csv",
    "9d6f5c220017f40c088cfe986f25ee517a26d1c1",
    "d2b4ad113b8b25e3a72dcb53764266a6f8ec2e94b3d0459f92d339b5c070270f"
  ],
  "m22101/funding.csv": [
    "research/m22101/funding.csv",
    "44caba96c07691d9df75f62a2a827ab13b0e5969",
    "4cfd6e503777034d18f1455f54cd88e1ff6831d4e4be223a3958e5c326cd4dc1"
  ],
  "m22101/portfolios.csv": [
    "research/m22101/portfolios.csv",
    "44caba96c07691d9df75f62a2a827ab13b0e5969",
    "d92e681370d8a6fb4006d4321eb1d8b0715629a7ae27e834aac429da52c429aa"
  ]
}
HERE=Path(__file__).resolve().parent

def collect(root,research):
    found={k:(c,name,i) for k,c,name,i,*_ in build(root)}
    def add(key):
        if key in found: raise ValueError(key)
        found[key]=(commit,name,i)
    commit,name=C,'scripts/m19100/scores195.csv'
    raw=(HERE/'scores195.csv').read_bytes()
    if hashlib.sha256(raw).hexdigest()!='04c4a292c518f31772775309a63e2be77d5402554e4cb6453cdc817cf29942e1':
        raise ValueError(name)
    for i,r in enumerate(csv.DictReader(io.StringIO(raw.decode())),1):
        if r['venue']=='early' and r['period']=='2022-23' and r['bp']=='7' and r['mode'] in ('193','194','195'):
            add('M19/'+r['mode']+'/limited=False')
    for local,(name,commit,digest) in sorted(PINS.items()):
        raw=(research/local).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=digest: raise ValueError(name)
        for i,r in enumerate(csv.DictReader(io.StringIO(raw.decode())),1):
            if r.get('era',r.get('market'))!='early' or r['bp']!='7':continue
            if local.endswith('/funding.csv'):
                add('M22/funding/'+r['symbol']+'/'+r['rule'])
            elif local.endswith('/portfolios.csv'):
                add('M22/portfolio/'+r['model'])
            elif 'slots' not in r:
                add('M23/1/'+r['model'])
            else:
                key='M23/'+r['slots']+'/'+r['model']
                if key not in found:add(key)
    return found

if __name__=='__main__':
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(['definition','commit','file','row'])
    for k,v in collect(*map(Path,sys.argv[1:])).items():out.writerow([k,*v])
