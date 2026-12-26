import csv
import hashlib
import io
from pathlib import Path
import unittest
from zipfile import ZipFile

from features135 import _inputs,_outcome,_bars,_index,PEERS,START,END,Q
from history import LOCK


class Features(unittest.TestCase):
    def setUp(self):
        self.t=START+9*Q
        self.bars={s:dict(close=[1.]*110) for s in (*PEERS,'BTC','ALGO')}
        self.bars['ALGO'].update(volume=list(range(1,111)),buy=[1.]*110)

    def test_exact_hours(self):
        self.bars['ALGO']['close'][4]=2.
        self.bars['ALGO']['close'][8]=3.
        for j,s in enumerate(PEERS):
            self.bars[s]['close'][0]=1.
            self.bars[s]['close'][4]=2.+j
            self.bars[s]['close'][8]=(2.+j)*(3.+j)
        observed=_inputs(self.t,self.bars)
        self.assertEqual(observed,(14.,4.,30.,4.,.5,[1.,2.,3.,4.,5.],[2.,3.,4.,5.,6.]))
        for bar in self.bars.values():
            for col in bar.values():
                col[9:]=[float('nan')]*101
        self.assertEqual(observed,_inputs(self.t,self.bars))

    def test_forward_exact_and_equal(self):
        for s in ('BTC','ETH'):
            for k in (12,24,104):
                self.bars[s]['close'][k]=1.01
        self.bars['BTC']['close'][24]=1.
        self.bars['ETH']['close'][104]=float('nan')
        self.assertEqual(_outcome(self.t,self.bars),(True,False,None))

    def test_end(self):
        t=END-4*Q
        class Index:
            def __len__(self):return (END-START)//Q
            def __getitem__(self,k):return k+1
        series={s:dict(close=Index()) for s in ('BTC','ETH')}
        self.assertEqual(_outcome(t,series),(True,None,None))

    def test_invalid_signal(self):
        for t in (START+8*Q,self.t+1,END,LOCK):
            with self.assertRaises(ValueError):
                _inputs(t,self.bars)

    def test_invalid_volume(self):
        for v in (10.,-1.,float('nan')):
            self.bars['ALGO']['buy'][1]=v
            with self.assertRaises(ValueError):
                _inputs(self.t,self.bars)

    def test_invalid_price(self):
        self.bars['ETH']['close'][4]=0.
        with self.assertRaises(ValueError):
            _inputs(self.t,self.bars)


def audit_volume(times,root=Path('/tmp')):
    """Optional offline reconciliation against original Binance USD-M CSV records."""
    import datetime as dt
    from collections import defaultdict
    by_file = defaultdict(set)
    cache = Path(root)/'m193/cache'
    raw = _bars(root,'ALGO')
    for ts in times:
        _index(ts)
        for k in range(1,9):
            at = ts-k*Q
            day = dt.datetime.fromtimestamp(at/1000,dt.timezone.utc)
            prefix = 'perp-ALGOUSDT-15m-'
            f = cache/f'{prefix}{day:%Y-%m}.zip'
            if not f.exists():
                f = cache/f'{prefix}{day:%Y-%m-%d}.zip'
            by_file[f].add(at)
    seen=set()
    for f,required in by_file.items():
        expected=Path(str(f)+'.CHECKSUM').read_text().split()[0]
        if hashlib.sha256(f.read_bytes()).hexdigest()!=expected:
            raise ValueError('checksum')
        with ZipFile(f) as z, z.open(z.namelist()[0]) as data:
            for row in csv.DictReader(io.TextIOWrapper(data,encoding='utf-8-sig')):
                at=int(row['open_time'])
                if at not in required:
                    continue
                i=(at-START)//Q
                if (at in seen or int(row['close_time'])!=at+Q-1
                    or float(row['volume'])!=raw['volume'][i]
                    or float(row['taker_buy_volume'])!=raw['buy'][i]):
                    raise ValueError('ALGO base-volume mismatch')
                seen.add(at)
    if seen!=set().union(*by_file.values()):
        raise ValueError('missing volume')
    return len(by_file),len(seen)
