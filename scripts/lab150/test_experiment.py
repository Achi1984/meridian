import gzip
import json
from pathlib import Path
import tempfile
import unittest
from display import render
from experiment import run, read_archive, encode, series, choose, combine, HOUR, DAY, BAR

T=20808*DAY


def loader(symbol,first,end):
    return ([dict(time=t,open=100.,close=100.,high=101.,low=99.,volume=100.)
             for t in range(first,end,BAR)],dict.fromkeys(range(first,end,8*HOUR),.0001),.01,8)


def arm(profit=10,n=5):
    return dict(closed=n,realized=profit,stress=profit-2,dd=5,net=profit,fees=2,funding=1)


class TestExperiment(unittest.TestCase):
    def test_no_backfill_no_account_writes(self):
        r,s=run(None,{},T+200000,loader,lambda:T+HOUR-1000)
        self.assertEqual((r['cutoff'],r['launch']),(T,T+HOUR))
        self.assertRaises(ValueError,run,dict(r,launch=T+2*HOUR),s,T+2*HOUR+200000,loader)
        self.assertEqual(len(r['history']['short']),16)
        self.assertEqual(len(r['history']['reversal']),25)
        self.assertIn('Wartet',render(r))
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'panel.gz'
            p.write_bytes(gzip.compress(encode(s)))
            saved=read_archive(p,r)
            self.assertRaises(ValueError,read_archive,p,dict(r,archive_sha256='bad'))
            again,_=run(json.loads(encode(r)),saved,T+2*HOUR+200000,loader)
            self.assertEqual(again['picks'],r['picks'])
            self.assertEqual(again['portfolio']['equity'],1000)
            self.assertEqual(len(again['forward']['short']),16)

    def test_one_bad_instrument_isolated(self):
        r,s=run(None,{},T+200000,loader,lambda:T+HOUR-1000)
        def zero(symbol,*args):
            panel=loader(symbol,*args)
            if symbol.startswith('ENA-'):
                panel[0][-1]['volume']=0
            return panel
        result,archive=run(r,s,T+2*HOUR+200000,zero)
        self.assertEqual(list(result['gaps']),['ENA'])
        self.assertEqual(archive['ENA'],s['ENA'])
        self.assertEqual(len(result['forward']['short']),14)
        self.assertEqual(len(result['forward']['reversal']),20)

    def test_selection_not_reoptimized(self):
        train=dict(reversal={'A':arm(12),'B':arm(11)},short={'S':arm(15)})
        check=dict(reversal={'A':arm(1),'B':arm(1000)},short={'S':arm(4,2)})
        picks=choose(train,check)
        self.assertIsNone(picks['reversal']['selected'])
        self.assertEqual(picks['short']['selected'],'S')
        self.assertIsNone(combine(picks,dict(short={}))['net'])
        result=combine(picks,check)
        self.assertEqual((result['equity'],result['stress'],result['cash_weight']),(1002,1,.5))

    def test_corrupt_prior_or_missing_settlement(self):
        prev=series('ICP',T,T+2*DAY,None,loader)
        prev['bars'][-1]['close']=100.5
        self.assertRaises(ValueError,series,'ICP',T,T+3*DAY,prev,loader)
        def missing(*args):
            bars,rates,tick,h=loader(*args)
            rates.pop(T)
            return bars,rates,tick,h
        self.assertRaises(ValueError,series,'ICP',T,T+DAY,None,missing)
