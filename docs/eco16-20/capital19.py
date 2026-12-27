"""ECO19. Independent inventory scan. Counts are row observations, not live risk.
extra19/extract.json contains a restricted export of five local source documents
with their original hashes. The export can be replayed but the five originals are
not distributed. Two Top100 and five central blobs are checked in full.
"""
from pathlib import Path
from datetime import datetime,timezone
from decimal import Decimal as D
import csv, json, hashlib

def check(ok):
    if not ok:
        raise ValueError("unreconciled snapshot")

def read(path,digest,blob=False):
    data=path.read_bytes()
    actual=(hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data) if blob else hashlib.sha256(data))
    check(actual.hexdigest()==digest)
    return data

def census(rows):
    counts=[int(r[10]) if r[10] else None for r in rows]
    check(all(i is None or i>=0 for i in counts))
    return dict(rows=len(rows),unknown=counts.count(None),flat=counts.count(0),
                occupied=sum(bool(i) for i in counts),reported_positions=sum(i or 0 for i in counts))

def match(stamp,row):
    dt=datetime.fromtimestamp(stamp/1000,timezone.utc) if isinstance(stamp,int) else datetime.fromisoformat(stamp)
    check(dt.replace(microsecond=0)==datetime.fromisoformat(row[2]) and dt.year==2026)

def run(base=Path(__file__).resolve().parents[1]):
    raw=read(base/'input/inventory.csv','5d2652f3302009fbdbb2504f6d9c3c1485fe2f5003ae1b7a0a2acffdbdaeea20')
    rows=list(csv.reader(raw.decode('utf-8-sig').splitlines(),delimiter=';'))[1:]
    check(len(rows)==65)
    main,other=rows[:25],rows[25:]
    primary={}
    for r in main:
        if int(r[10]):
            p=json.loads(read(base/'states'/(r[1]+'.json'),r[19],True),parse_float=D)['positions']
            check(len(p)==int(r[10]))
            primary[r[1]]=p
    a,b=[primary['mr-paper-mr0'+n]['H'] for n in ('8','9')]
    check(all(a[k]==b[k] for k in ('key','side','qty','entry','at')) and a['side']==-1)
    entries=[p['entry']*abs(p['qty']) for book in primary.values() for p in book.values()]
    maker=primary['v12-maker108']['PUMP']
    extra=base/'extra19'
    offers=[]
    for r,key in zip(other[:3],(None,'baseline','excludeUsdStablecoins')):
        snapshot=json.loads(read(extra/r[18].split('/')[-1],r[19],True))
        match(snapshot['asOf'],r)
        book=snapshot if key is None else snapshot['accounts'][key]
        check(len(book['positions'])==int(r[10])==1)
        offers.append(book['positions']['PUMP-USDT'])
    check(offers[1]==offers[2])
    amounts=[D(p['costUSDT']) for p in offers]
    sidecar=json.loads(read(extra/'extract.json','11ebef98cc4b34a3a439c2c63cc0d58e9b8846427866b55bdd40df81f8b45337'),parse_float=D)
    for r in other[3:]:
        if not int(r[10] or 0):continue
        f=r[18].split('/')[-1][:-5]
        obj=sidecar[f]
        match(obj['asof'],r)
        v=obj['data']
        if isinstance(v,dict):check(v[r[1].split()[-1]] and int(r[10])==1)
        else:check((len(v) if isinstance(v,list) else int(bool(v)))==int(r[10]))
    wallet=sidecar['wallet-paper']['data'][0]
    old=sidecar['btc-macd-ema200-forward']['data']
    check(old['baseline']==old['filtered'])
    return dict(state='LOCKED',central=census(main),other=census(other),
                central_entry_usdt=sum(entries),top100_cost_usdt=sum(amounts),
                pump_four_records_usdt=maker['qty']*maker['entry']+sum(amounts),
                wallet_entry_usdt=wallet['entry']*abs(wallet['qty']),
                duplicates=['H short MR08/MR09','PUMP Top100 A/B','BTC MACD archived baseline/filtered'],
                carry_btc_quantity=sidecar['btc-funding-carry']['data'],
                demo_instruments=sidecar['okx-demo-d2']['data'],
                unknown_accounts=[r[1] for r in other if not r[10]],
                synchronized_gross=None,margin=None)

if __name__=='__main__':
    print(json.dumps(run(),default=str,indent=2))
