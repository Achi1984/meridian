import unittest
import json
from paper import init,step,totals,BAR,MIN,COST

T=200*BAR

def bar(t,p=100.):
    return dict(time=t,open=p,high=p,low=p,close=p,volume=1.)

class Paper(unittest.TestCase):
    def setUp(self):
        self.bars=[bar(t,99.) for t in range(T-120*BAR,T,BAR)]
        self.bars[-1]=dict(bar(T-BAR),volume=2.)
        self.quotes=dict(status='ok',symbol='BTC-USDT-SWAP',observed=T+4*MIN+513,
                         book_ts=T+4*MIN,bid=99.99,ask=100.)
        self.minutes=[bar(t) for t in range(T+4*MIN,T+BAR,MIN)]
        self.a=init(T-2*BAR)

    def launch(self,side=None,confirmed=True):
        return step(self.a,'BTC',self.bars,{},self.quotes,{1:confirmed,-1:confirmed},T+4*MIN+700,
                    cascade_side=side)

    def test_inception_and_exactly_once(self):
        s=self.launch()
        p=s['markets']['BTC']['position']
        self.assertEqual(p['entry'],100)
        self.assertEqual(totals(self.a)['equity'],1000.)
        self.assertAlmostEqual(totals(s)['net'],(-.01-COST*199.99)*p['qty'])
        self.assertEqual(step(json.loads(json.dumps(s)),'BTC',self.bars,{},None,{},T+6*MIN),s)
        self.a=init(T-BAR+1)
        self.assertEqual(totals(self.launch())['open'],0)

    def test_bad_or_late_snapshot_no_retry(self):
        self.quotes['book_ts']=T-1
        self.assertEqual(self.launch()['markets']['BTC']['blocked'],1)
        out=step(self.a,'BTC',self.bars,{},self.quotes,{1:True},T+11*MIN)
        self.assertEqual(totals(out)['open'],0)
        self.assertEqual(out['markets']['BTC']['skipped'],2)
        self.quotes['book_ts']=T+4*MIN
        self.a=self.launch(confirmed=False)
        self.assertEqual(totals(self.launch())['open'],0)

    def test_exit_and_funding(self):
        s=self.launch()
        # Early adverse movement before actual entry must be ignored.
        future=[dict(bar(T),low=70.)]+[bar(T+i*BAR) for i in range(1,16)]
        with self.assertRaises(ValueError):
            step(s,'BTC',self.bars+future,{},None,{},T+16*BAR,self.minutes[1:])
        out=step(s,'BTC',self.bars+future,{T:.10,T+4*BAR:.001},None,{},T+16*BAR,self.minutes)
        r=out['journal'][0]
        self.assertEqual(r['reason'],'time')
        self.assertAlmostEqual(r['funding'],-.001*r['qty']*100)
        self.assertAlmostEqual(totals(out)['net'],(-.1-COST*200)*r['qty'])
        self.assertEqual(totals(s)['closed'],0)

    def test_stops(self):
        s=self.launch()
        self.minutes[0]=dict(bar(self.minutes[0]['time']),open=90.,low=90.)
        out=step(s,'BTC',self.bars+[bar(T)],{},None,{},T+BAR,self.minutes)
        self.assertEqual(out['journal'][0]['price'],98.5)
        self.minutes[0]=bar(self.minutes[0]['time'])
        out=step(s,'BTC',self.bars+[bar(T)],{},None,{},T+BAR,self.minutes)
        out=step(out,'BTC',self.bars+[bar(T),bar(T+BAR,95.)],{},None,{},T+2*BAR)
        self.assertEqual(out['journal'][0]['price'],95.)

    def test_bad_volume_preserves_exit(self):
        state=self.launch()
        self.minutes[-1]['low']=90.
        new=bar(T)
        new['volume']=0
        out=step(state,'BTC',self.bars+[new],{},None,{},T+BAR,self.minutes)
        self.assertEqual(totals(out)['closed'],1)
        self.assertEqual(totals(out)['open'],0)

    def test_cascade(self):
        self.assertEqual(totals(self.launch(0))['open'],0)
        self.assertEqual(totals(self.launch(-1,False))['open'],0)
        p=self.launch(-1)['markets']['BTC']['position']
        self.assertEqual((p['source'],p['side'],p['entry']),('cascade',-1,99.99))
