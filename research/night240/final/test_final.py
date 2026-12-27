"""Morning tests. No network. Use a separate #2784 checkout for RE_REF."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
import pandas as pd
import numpy as np
from audit_final import HERE, compare, read, guard, drawdown
from execution230 import audit, extract, fixture


class Final(unittest.TestCase):
    def setUp(self):
        guard()

    def test_missing_quotes(self):
        with self.assertRaises(ValueError):
            audit([], [100])

    def test_old_quotes(self):
        rows = [(t,10,11,30,40,1200,1000) for t in (1,999)]
        for x in audit(rows,[1000]):
            if x['sample'] in ('signal','planned_entry'):
                self.assertEqual(x['total'],0)
            if x['sample']=='archive':
                self.assertIsNone(x['total'])

    def test_short_book(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)/'m194'
            (folder/'depth').mkdir(parents=True)
            spec = dict(instId='ALGO-USDT-SWAP',ctValCcy='ALGO',ctVal='10',lotSz='1')
            (folder/'depth/spec.json').write_text(json.dumps(spec))
            book = dict(ts=100,bids=[[99-i,1] for i in range(19)],asks=[[101+i,1] for i in range(20)])
            (folder/'book').write_text(json.dumps(dict(data=[book])))
            with self.assertRaisesRegex(ValueError,'depth'):
                extract(Path(name))

    def test_raw_book(self):
        self.assertEqual(extract(Path(os.environ['M19_CACHE'])),fixture())

    def test_drawdown(self):
        self.assertAlmostEqual(drawdown([1100.,880.,1050.]),20)
        self.assertAlmostEqual(drawdown([850.,900.]),15)
        with self.assertRaises(ValueError):
            drawdown([np.nan])

    def test_risk(self):
        risks = pd.read_csv(HERE/'risk.csv')
        carry = read('carry220').rename(columns={'era':'period'})
        proxy = read('cascade225').assign(rule='proxy')
        actual = pd.concat([carry,proxy]).rename(columns={'symbol':'coin'})
        keys = ['coin','period','bp','rule']
        m = risks.merge(actual,on=keys,validate='one_to_one')
        self.assertEqual((len(m),m.n_x.sum()),(24,1956))
        self.assertTrue((m.n_x==m.n_y).all())
        np.testing.assert_allclose(m.net_x,m.net_y,rtol=0,atol=5.1e-7)
        np.testing.assert_allclose(m.closed_dd,m.realized_dd_pct,rtol=0,atol=5.1e-7)
        self.assertTrue((m.exit_dd>=m.closed_dd).all())

    def test_comparison(self):
        data = compare()
        self.assertEqual(len(data),84)
        self.assertTrue(data.groupby(['period','venue','base','bp']).size().eq(7).all())
        pd.testing.assert_frame_equal(data.reset_index(drop=True),pd.read_csv(HERE/'comparison.csv'),
                                      atol=1e-6,rtol=0)

    def test_sources(self):
        sources = pd.read_csv(HERE/'sources.csv')
        self.assertEqual(len(sources),81)
        for row in sources.itertuples():
            guard()
            path = HERE.parents[2]/row.path
            if row.pr==2784:
                path = Path(os.environ['RE_REF'])/path.name
            raw = path.read_bytes()
            self.assertEqual(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),
                             row.git_blob,row.path)

    def test_matrix(self):
        data = pd.read_csv(HERE/'matrix.csv')
        self.assertEqual(len(data),45)
        self.assertEqual(set(data.id),set(pd.read_csv(HERE.parent/'f/coverage240.csv').id))
        self.assertFalse(data.isna().any().any())
        sources = set(pd.read_csv(HERE/'sources.csv').path)
        for x in data.itertuples():
            self.assertIn(x.evidence,sources)
            self.assertIn(x.status,['getestet','umgesetzt','unvollständig','blockiert'])
