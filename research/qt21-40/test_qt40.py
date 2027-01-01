import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
import pandas as pd
from demo import fixture
from trader import VERSION,replay,journal
from execution40 import liquidity,assess,mt
from returns40 import analyze,episode,tails,stress
from freeze40 import bind


class Tests(unittest.TestCase):
    def test_ties(self):
        self.assertEqual(episode([10,10,5,10,5]),(.5,1,2,3))
        self.assertEqual(episode([10,11]),(0,0,0,0))
        self.assertIsNone(episode([10,8])[-1])

    def test_tails(self):
        self.assertEqual(tails([-1,-1],[0,1]),(1,1,0.,-1.))
        self.assertEqual(tails(list(range(21)),list(range(21))[::-1])[:2],(2,0))
        for bad in [[],[1,2],[float('nan')]]:
            with self.assertRaises(ValueError):
                tails([1],bad)

    def test_windows(self):
        x=np.r_[100,100,np.ones(62)*95,75]
        r=stress(x,list(range(len(x))))
        self.assertEqual((r['windows'],r['negative'],r['worst63_pct']),(1,1,-25))

    def test_link(self):
        sources,loss,t=analyze()
        self.assertEqual((len(sources),len(loss),len(t)),(16,32,16))
        prev=pd.read_csv('../qt02-20/portfolio.csv',dtype={'lag':str}).rename(columns={'model':'name'})
        keys=['era','cost','lag','name']
        pairs=loss.merge(prev,on=keys+['kind'],validate='one_to_one')
        self.assertEqual(len(pairs),32)
        np.testing.assert_allclose(pairs.dd_pct_x,pairs.dd_pct_y,rtol=0,atol=1e-8)
        for k,col in [('full','full_cost'),('QT01','charges')]:
            z=sources.merge(prev.query('kind==@k'),on=keys,validate='one_to_one')
            self.assertEqual(len(z),16)
            total=z.model+z[col]+(z.exposure if k=='QT01' else 0)
            np.testing.assert_allclose(1000*np.exp(total/100),z.end_usd,rtol=0,atol=1e-7)

    def test_books(self):
        a=liquidity()
        self.assertEqual((a['matched_pairs'],a['legs']['entry']['count']),(0,9))
        self.assertIsNone(a['execution_net'])
        self.assertEqual(a['old_books'],a['valid']+sum(a['excluded'].values()))
        b=dict(request=1,asof=2,received=3,asks=[['1','10']],bids=[['0.9','1000']])
        with self.assertRaises(ValueError):
            assess(b)
        b.update(asks=[['1','100']],received=60002)
        with self.assertRaises(ValueError):
            assess(b)

    def test_group(self):
        m=mt()
        self.assertAlmostEqual(sum(m['gross_share_pct'].values()),100)
        self.assertIsNone(m['corrected_net'])

    def test_register(self):
        cal,bars=fixture()
        with tempfile.TemporaryDirectory() as d:
            paths=[Path(d)/m for m in ['RE134','RE81']]
            def save(path,n,adjust=False):
                cfg=dict(version=VERSION,symbol=path.name,kind='model',terminal=False,
                         cost='base',freeze=str(cal[119]))
                rows=bars[:n]
                if adjust:
                    rows[0]=(cal[0],110.)
                journal(path,json.dumps(cfg),replay(cal,rows,'base'))
            for p in paths:
                save(p,120)
            digest=bind(*paths)['digest']
            with self.assertRaises(ValueError):
                bind(*paths,digest)
            save(paths[0],125)
            with self.assertRaises(ValueError):
                bind(*paths,digest)
            save(paths[1],125)
            self.assertEqual(bind(*paths,digest)['models']['RE134']['sessions'],5)
            with self.assertRaises(ValueError):
                bind(*paths)
            changed=Path(d)/'replacement'/'RE134'
            changed.parent.mkdir()
            save(changed,125,True)
            with self.assertRaises(ValueError):
                bind(changed,paths[1],digest)
