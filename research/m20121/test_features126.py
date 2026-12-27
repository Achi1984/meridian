import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from features126 import BAR, BASE, END, START, build, calculate, load


class Features(unittest.TestCase):
    def setUp(self):
        self.p=[100.]*4+[110.]*4+[104.5]
        self.b=[100.]*8+[98.]
        self.v=[1.]*5+[2.]*4

    def test_decimals(self):
        actual=calculate(self.p,self.b,self.v,8)
        for x,y in zip(actual,(-.05,-.15,-.02,-.03,2.)):
            self.assertAlmostEqual(x,y)

    def test_no_future(self):
        a=calculate(self.p,self.b,self.v,8)
        for series in (self.p,self.b,self.v):
            series.append(1e9)
        self.assertEqual(calculate(self.p,self.b,self.v,8),a)

    def test_gaps(self):
        self.assertIsNone(calculate(self.p,self.b,self.v,7))
        for values in (self.b,self.p,self.v):
            keep=values[6]
            for bad in (0,-1,float('inf'),float('nan')):
                values[6]=bad
                self.assertIsNone(calculate(self.p,self.b,self.v,8))
            values[6]=keep

    @staticmethod
    def archive(root,coin,k,broken=False):
        target=Path(root)/'m19205'/f'spot-{coin}USDT-15m-2022-01.zip'
        target.parent.mkdir(exist_ok=True)
        text=''
        for n in range(10):
            a=START+(n-9)*BAR
            end=k*(a+BAR)-1-int(broken and n==7)
            close=200 if n==9 else 100
            text+=f'{a*k},1,1,1,{close},1,{end}\n'
        with ZipFile(target,'w') as archive:
            archive.writestr('x.csv',text)
        Path(str(target)+'.CHECKSUM').write_text(sha256(target.read_bytes()).hexdigest())
        return target

    def test_alignment(self):
        with TemporaryDirectory() as root:
            self.archive(root,'ETH',1000)
            self.archive(root,'BTC',1)
            lookup=build(root)
            self.assertEqual(lookup('ETH',START),(0.,0.,0.,0.,1.))
            self.assertEqual(lookup('ETH',START+BAR-1)[0],0)
            self.assertEqual(lookup('ETH',START+BAR)[0],1)
            self.assertIsNone(lookup('XRP',START))

    def test_bad_close(self):
        with TemporaryDirectory() as root:
            self.archive(root,'ETH',1000,True)
            self.archive(root,'BTC',1)
            self.assertIsNone(build(root)('ETH',START))

    def test_digest(self):
        with TemporaryDirectory() as root:
            path=self.archive(root,'ETH',1)
            path.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                build(root)

    def test_locked_period(self):
        with TemporaryDirectory() as root:
            lookup=build(root)
            for t in (START-1,END,END+BAR):
                with self.assertRaises(ValueError):
                    lookup('ADA',t)
            with self.assertRaises(ValueError):
                lookup('ALGO',START)


def check_archive(DATA,study):
    """Independent decimal replay, keyed by raw exchange close timestamps."""
    import csv,math,hashlib,zipfile,io
    import features126 as f
    from decimal import Decimal as D
    from collections import defaultdict
    lookup=f.build(DATA)
    obs=defaultdict(set)
    needed=defaultdict(set)
    for x in csv.DictReader(study.open()):
        if x['bp']!='14':continue
        if not f.START<=int(x['entry'])<int(x['old_end'])<f.END: raise ValueError('locked')
        sym=x['symbol']
        for ts in range(int(x['entry'])+900000,int(x['old_end']),900000):
            obs[sym].add(ts)
            for t in range(ts-8*900000,ts+900000,900000):
                needed[sym].add(t)
                needed['BTC'].add(t)
    def extract(s):
        d={}
        for y in range(2022,2027):
            for m in range(1,13 if y<2026 else 12):
                key=f'{y}-{m:02}'
                folder='m19205' if y<2024 else 'm193/cache' if s in {'BTC','ETH'} else 'm195transfer/cache'
                path=DATA/folder/f'spot-{s}USDT-15m-{key}.zip'
                data=path.read_bytes()
                digest=hashlib.sha256(data).hexdigest()
                if digest!=Path(str(path)+'.CHECKSUM').read_text().split()[0]: raise ValueError('digest')
                hashes.append(f'{path.name} {digest}\n')
                with zipfile.ZipFile(io.BytesIO(data)) as z:
                    file=z.namelist()[0]
                    with io.TextIOWrapper(z.open(file)) as handle:
                        for r in csv.reader(handle):
                            b=int(r[6])+1
                            if b>=10**15:b//=1000
                            if b not in needed[s] or int(r[0])//(1000 if len(r[0])>13 else 1)!=b-900000: continue
                            if D(r[5])!=0: d[b]=(D(r[4]),D(r[5]))
        return d
    hashes=[]
    btc=extract('BTC')
    for s,marks in obs.items():
        d=extract(s)
        missing=0
        worst=0
        for t in marks:
            itr=range(t-7200000,t+900000,900000)
            actual=lookup(s,t)
            if not (all(u in d for u in itr) and all(u in btc for u in range(t-3600000,t+900000,900000))):
                if actual is not None: raise ValueError('gap')
                missing+=1
                continue
            ps=[d[u][0] for u in itr]
            v=[d[u][1] for u in itr]
            h=(ps[-1]-ps[4])/ps[4]
            p=(ps[4]-ps[0])/ps[0]
            b=(btc[t][0]-btc[t-3600000][0])/btc[t-3600000][0]
            ref=[h,h-p,b,h-b,sum(v[-4:])/sum(v[1:5])]
            for value,w in zip(actual,ref):
                if not math.isclose(value,float(w),abs_tol=1e-12,rel_tol=1e-12): raise ValueError('value')
                worst=max(worst,abs(value-float(w)))
        print(s,len(marks),missing,worst,flush=True)
    print(len(hashes),hashlib.sha256("".join(sorted(hashes)).encode()).hexdigest())


if __name__=='__main__':
    import sys
    check_archive(*map(Path,sys.argv[1:]))
