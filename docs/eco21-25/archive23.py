"""ECO23. Offline archive coverage only. No interpolation or trading.

extra23/maker.json.gz contains 171 local Maker108 paper event files, indexed by
filename and reserialized as compact JSON. The 12 positive files were checked
as decoded JSON against GitHub Achi1984/meridian at revision
a535a0c6ad4d84aa569df05fb037066f8dabaeda, events/<filename>. Nested orders
can repeat earlier quotes. One observation per symbol and exchange timestamp.
depth.json.gz is the local M19.4 depth folder including spec.json. The two
older snapshots and operational times come from ECO16–20. All are December
2026 operating records. No assertion of complete market/venue coverage.
"""
import json,gzip,hashlib
from datetime import datetime
from pathlib import Path

def read(path,digest):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError('archive mismatch')
    return json.loads(gzip.decompress(raw) if path.suffix=='.gz' else raw)

def ms(s):
    t=datetime.fromisoformat(s)
    return int(t.timestamp())*1000+t.microsecond//1000

def run(base=Path(__file__).resolve().parents[1]):
    p=base/'extra23'
    maker=read(p/'maker.json.gz','5c2e6b4db09d15635596348ebb640a29f6610f18e6e49d86aeaf48c282467626')
    depth=read(p/'depth.json.gz','c838293db9fc9b688cdf0ec2dff897f82abc8d0b1385947db429547b15521f41')
    old=read(base/'proof/quotes.json','4ab993e83a482c8ea73fbef384c7469f2049743aae110ebe20a4976c79ee50ed')
    evidence=read(base/'diagnosis.json','a14afd3664d02b15046ad504ec6c54ae1fe5eddd470bf1d6402da7e900e5632c')
    if depth.pop('spec.json')['instId']!='ALGO-USDT-SWAP':
        raise ValueError('instrument mismatch')
    quotes={'ALGO':{},'WLD':{}}
    def add(asset,t,bid,ask,src):
        if not (1796083200000<=t<1798758000000 and 0<float(bid)<float(ask)):
            raise ValueError('invalid quote')
        known=quotes[asset].setdefault(t,(bid,ask,src))
        if known[:2]!=(bid,ask):
            raise ValueError('conflicting evidence')
    for file,events in maker.items():
        for event in events:
            if event.get('coin') in quotes and 'bid' in event:
                add(event['coin'],event['exchange_ms'],event['bid'],event['ask'],file)
    counts={k:len(v) for k,v in quotes.items()}
    for file,b in depth.items():
        if int(b['ts'])!=int(file.split('.')[0]) or min(len(b['asks']),len(b['bids']))<1:
            raise ValueError('missing depth')
        add('ALGO',int(b['ts']),b['bids'][0][0],b['asks'][0][0],file)
    for q in old:
        add('ALGO',q['quote_ms'],q['bid'],q['ask'],'ECO16')
    result={'maker_files':len(maker),'maker_quotes':counts,'depth_algo':len(depth),
            'old_algo':len(old),'books':{},'state':'BLOCKED'}
    for symbol,key in [('ALGO','v12-algo-240'),('WLD','WLD')]:
        book=quotes[symbol]
        offsets=[]
        for r in evidence['books'][key]['rows']:
            for leg,t in [('entry','seen_utc'),('exit','exit_evidence_utc')]:
                at=ms(r[t])
                nearest=min(book,key=lambda x:abs(x-at))
                offsets.append(dict(leg=leg,operational_utc=r[t],delta_ms=nearest-at,source=book[nearest][2]))
        result['books'][symbol]=dict(snapshots=len(book),legs=len(offsets),
            min_abs_ms=min(abs(x['delta_ms']) for x in offsets),
            nearest=offsets,arrival_evidence=None,executable_net=None)
    return result

if __name__=='__main__':
    print(json.dumps(run(),indent=2))
