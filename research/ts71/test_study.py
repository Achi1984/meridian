import json,unittest,subprocess,sys
from unittest.mock import patch
from study import ROOT,report,risk,pairs,budget
from depth import walk,stream
import pandas as pd
import numpy as np

class Audit(unittest.TestCase):
    def setUp(self):
        self.x=json.loads((ROOT/'depth.json').read_text())[0]
    def test_book(self):
        self.assertEqual(walk(self.x,'buy',1000)['levels'],4)
        self.assertEqual(walk(self.x,'sell',1000)['levels'],5)
        self.assertIsNone(walk(self.x,'sell',1000)['fill'])
        self.assertEqual(walk(self.x,'buy',.1)['depth'],'below_minimum')
    def test_thin(self):
        self.x['book']['asks']=self.x['book']['asks'][:1]
        self.assertEqual(walk(self.x,'buy',1000)['depth'],'insufficient')
    def test_stale(self):
        self.x['received']+=1001
        self.assertIsNone(walk(self.x,'buy',1000)['fits_top'])
    def test_invalid(self):
        self.x['book']['asks'][1]=self.x['book']['asks'][0]
        with self.assertRaises(ValueError):
            walk(self.x,'buy',1000)
    def test_stream(self):
        t=self.x['started']
        signal=dict(observed_ms=t-1,model_ms=t-1000,side='buy',instrument=self.x['instrument'],id='a',stake=1000)
        self.x['signal']=signal
        with patch('depth.collect',return_value=self.x):
            a,b,c=list(stream([json.dumps(signal)]*2+['bad'],{signal['instrument']:self.x['spec']}))
        self.assertEqual(a['assessment']['model_to_observed_ms'],999)
        self.assertIn('gap',b)
        self.assertIn('gap',c)
        signal['side']='sell'
        with self.assertRaises(ValueError):
            walk(self.x,'buy',1000)
    def test_no_future(self):
        path=pd.Series(1000*np.cumprod(1+.01*np.sin(np.arange(300))),index=pd.date_range('2000-01-01',periods=300))
        a=risk(path,.001)[1]
        path.iloc[260:]*=.5
        b=risk(path,.001)[1]
        np.testing.assert_array_equal(a[:9],b[:9])
        self.assertNotEqual(a[9],b[9])
        self.assertTrue((a<=1).all())
    def test_cash_slot(self):
        x=budget()
        self.assertEqual(x['residual']['cash_weeks'],1)
        self.assertEqual(x['residual']['gross_min_usdt'],750)
        self.assertIsNone(x['combined_peak'])
    def test_full_snapshot(self):
        self.assertEqual(report(),json.loads((ROOT/'summary.json').read_text()))
    def test_claude(self):
        ref=json.loads(subprocess.check_output([sys.executable,ROOT/'../ts71-claude/counter_calc.py',
            ROOT/'../ts61/daily.csv.gz','--json']))
        df=pairs().set_index(['era','cost','lag','model'])
        self.assertEqual((len(ref),len(df)),(8,16))
        for row in ref:
            for m in ['RE134','RE81']:
                line=df.loc[(row['era'],row['cost'],int(row['lag']),m)]
                self.assertAlmostEqual(line.cagr,row[m]['cagr']*100,places=8)
                self.assertAlmostEqual(line.end_usd,row[m]['equity']*1000,places=7)
    def test_capacity(self):
        from capacity import capacity
        a={'ALGO-120':(5,450),'ALGO-240':(5,450),'WLD':(5,100),'momentum':(5,0)}
        self.assertEqual(capacity(5,a,{'momentum':1000})['reservations']['momentum'],0)
        a['ALGO-120']=(5,0)
        self.assertEqual(capacity(5,a,{'ALGO-120':1000,'momentum':1000})['reservations']['momentum'],225)
        with self.assertRaises(ValueError):
            capacity(6,a,{})
        del a['momentum']
        with self.assertRaises(ValueError):
            capacity(5,a,{})
