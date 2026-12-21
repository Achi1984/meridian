import json
import unittest
from filters import analyze, audit, BAR, render, execution

T=1797811200000
NOW=T+BAR


def receipt(data):
    raw=json.dumps(data)
    return dict(raw=raw,blob_sha=audit.blob_sha(raw))


def history():
    fee=.0002*100+.0005*105
    t=dict(entry=100,size=1,fees=fee,funding=.1,side=1,net=5-fee-.1,
           signal_time=T-BAR,entry_time=T,exit_time=NOW,through_ms=T+1000)
    ref=dict(status='ok',open=0,fills=1,variant='LS11-ref',missing_features=[],
             trades=[t],equity=1000+t['net'])
    return {'quant-LS11-ref':ref,'quant-LS15':dict(ref,trades=[],fills=0,
            equity=1000,variant='LS15'),'features':{str(T):dict(flow_verified=True,
            checks=dict(LS15=False))}}


def book():
    return dict(time=NOW,T=NOW-50,seqId=1,bids=[[100,100]],asks=[[100.01,100]])


class FilterTest(unittest.TestCase):
    def test_paired_outcome_includes_funding_once(self):
        h=analyze(dict(history=receipt(history())),None,NOW)['history']
        self.assertAlmostEqual(h['ref']['net'],4.8275)
        self.assertIsNone(h['ref']['stress'])
        self.assertAlmostEqual(h['rows'][0]['delta'],-4.8275)
        self.assertAlmostEqual(h['rows'][0]['missed_profit'],4.8275)
        self.assertTrue(h['rows'][1]['unavailable'])

    def test_missing_feature_not_counted_as_rejected(self):
        raw=history()
        raw['features'][str(T)]['flow_verified']=False
        row=analyze(dict(history=receipt(raw)),None,NOW)['history']['rows'][0]
        self.assertEqual((row['ignored'],row['unknown']),(0,1))

    def test_mismatch_and_lookahead(self):
        raw=history()
        for bad in [dict(receipt(raw),blob_sha='bad'),
                    receipt(dict(raw,**{'quant-LS11-ref':dict(raw['quant-LS11-ref'],open=1)}))]:
            self.assertIsNone(analyze(dict(history=bad),None,NOW)['history'])
        self.assertIsNone(analyze(dict(history=receipt(raw)),None,NOW-1)['history'])
        raw['quant-LS11-ref']['trades'][0]['fees']=0
        self.assertIsNone(analyze(dict(history=receipt(raw)),None,NOW)['history'])

    def test_depth_and_costs(self):
        d=execution(book(),NOW)
        self.assertEqual(d['flags'],[])
        self.assertAlmostEqual(d['taker_cost']['100'],100-100*100/100.01+.0007*(100+100*100/100.01))
        thin=execution(dict(book(),bids=[[99,2]]),NOW+2*audit.HOUR)
        self.assertIsNone(thin['taker_cost']['1000'])
        self.assertIn('Spread',thin['flags'])
        self.assertIn('veraltet',thin['flags'])
        self.assertIn('Tiefe unbelegt',thin['flags'])

    def test_bad_books_are_isolated(self):
        raw=receipt(dict(ETH=dict(book(),time=NOW+1),SOL=book(),
                         LTC=dict(book(),bids=[[102,100]])))
        data=analyze(dict(depth=raw),None,NOW)
        self.assertIsNone(data['depth']['ETH'])
        self.assertIsNone(data['depth']['LTC'])
        self.assertIn('Stichprobe',render(data))

    def test_original_not_used_as_passive_fill(self):
        self.assertIsNone(analyze({},dict(source='original'),NOW)['shadow'])
