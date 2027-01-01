"""Reproduce the neutral ledger using the OKX public archives."""
from study760 import *
from hashlib import sha256

def build():
    momentum()
    btc=prices()
    archived=json.loads(Path('part5').read_text())
    rows=[]
    pins={}
    for i in range(5):
        c='SOL' if i==4 else 'WLD'
        y=min(2026,2023+i)
        raw=Path(f'part{i}').read_bytes()
        pins[f'part{i}']=sha256(raw).hexdigest()
        bars={b[0]:b for b in json.loads(raw)}
        a=ts(2023,8,3) if y==2023 else ts(y)
        b=ts(2024) if y==2023 else ts(y,12)
        assert sorted(bars)==list(range(a-172800,b,1800))
        rates={}
        for name,(digest,f) in archived[c+str(y)].items():
            pins[name]=digest
            for symbol,rate,ms in f[1:]:
                t=int(ms)//3600000*3600
                if a<=t<b:
                    assert int(ms)-1000*t<=60000 and symbol==c+'-USDT-SWAP' and t not in rates
                    assert abs(float(rate))<1
                    rates[t]=float(rate)
        assert sorted(rates)==list(range(a,b,28800))
        if y==2026:
            h,prev,_=json.loads((ROOT/f'guide710/{c}.json').read_text())
            assert all(bars[int(k)]==v for k,v in h.items() if int(k)<b)
            assert all(abs(rates[int(k)]-v)<1e-10 for k,v in prev.items() if int(k)<b)
        signals=active_signals(a,b,bars,btc)
        for r in run(a,b,bars,rates,signals,'neutral'):
            rows.append([c,y,*r])
    save('okx','coin year start end side entry exit funding size neutral rising kind',rows)
    Path('pins.json').write_text(json.dumps(pins,indent=1,sort_keys=True)+'\n')

if __name__=='__main__':
    build()
