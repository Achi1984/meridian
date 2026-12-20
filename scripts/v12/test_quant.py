import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import flow
import lab
import quant
from sweep import BAR, DAY


class QuantTest(unittest.TestCase):
    def setUp(self):
        self.bars = [dict(open=100,high=105,low=100,close=100,volume=100,
                          time=i*BAR) for i in range(288)]
        self.costs = dict(lab.COST,funding={i*BAR:0 for i in range(0,288,32)})

    def test_strict_flow_and_independent_gates(self):
        at = 3*DAY
        row = dict(version=flow.VERSION,at=at,first_ms=at-BAR,last_ms=at-1,
                   vpin=.31,entropy=1.,contracts=100,prints=200)
        def gates(**args):
            return quant.filters(self.bars,287,at,{str(at):dict(row,**args)})['checks']
        self.assertEqual(list(gates().values())[:3],[False,True,False])
        self.assertEqual(list(gates(vpin=.3,entropy=.9).values())[:3],[True]*3)
        self.assertEqual(list(gates(vpin=.2,entropy=.89).values())[:3],[True,False,False])
        self.assertIsNone(gates(contracts=99)['LS15'])
        orders = {at:(287,1,100,99)}
        self.assertEqual(quant.reconcile({str(at):dict(row,contracts=99)},orders,self.bars),{})
        self.assertIn(str(at),quant.reconcile({str(at):row},orders,self.bars))
        self.assertIsNone(gates(last_ms=at)['LS17'])
        self.bars[-1]['volume']=0
        self.assertIsNone(gates()['LS20'])

    def test_range_and_history(self):
        self.assertAlmostEqual(quant.parkinson(self.bars),.02930,places=5)
        self.assertIsNone(quant.hurst(self.bars[-257:]))
        for i,b in enumerate(self.bars):
            b['close'] += math.sin(i/8)
        f = quant.filters(self.bars,260,261*BAR,{})
        self.assertTrue(math.isfinite(f['hurst']))
        self.bars[261]['high']=1e8
        self.assertEqual(f,quant.filters(self.bars,260,261*BAR,{}))

    def test_integration_isolated(self):
        report={'rows':[]}
        records,journal={},[]
        with tempfile.TemporaryDirectory() as root, patch('quant.flow.refresh',return_value={}):
            quant.study(self.bars,self.costs,[],None,Path(root),report,records,journal,lab.digest)
            self.assertEqual([p.name for p in Path(root).iterdir()],['flow.json'])
        self.assertEqual(len(journal),26)
        self.assertIsNone(records['quant-LS22'])
        self.assertEqual(records['quant-LS25']['equity'],1000)
        json.dumps(records,allow_nan=False)

    def test_pinned_input_and_volume_retry(self):
        here = Path(__file__).parent
        times = {item['at'] for item in json.loads((here/'ls11_evidence.json').read_text())['results']}
        rows = json.loads((here/'flow_evidence.json').read_text())['results']
        self.assertEqual(set(map(int,rows)),times)
        for t in times:
            r = rows[str(t)]
            self.assertTrue(flow._valid(r,t))
            self.assertEqual(sum(r['classes']),flow.BUCKETS)
            self.assertAlmostEqual(r['entropy'], -sum(x/50*math.log2(x/50)
                                                       for x in r['classes'] if x))
        with patch.object(flow.archive,'_file') as load:
            self.assertEqual(flow.refresh(times,rows),rows)
            load.assert_not_called()

    def test_missing_is_not_a_zero_or_a_rejection(self):
        at = 2*DAY
        orders = {at:(191,1,100,99)}
        features = {at:quant.filters(self.bars,191,at,{})}
        results = dict(quant.book_tests(self.bars,self.costs,orders,{},features,1))
        self.assertEqual(results['LS15']['status'],'blocked')
        self.assertEqual(results['LS15']['missing_features'],[at])
        self.assertEqual(results['LS15']['filtered'],0)
        self.assertEqual(results['LS11-ref']['status'],'blocked')
