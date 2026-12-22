import unittest
from capture import capture, digest, Replay
from engine108 import advance, initial, BAR, HOLD

END=20808*96*BAR
INST='ONDO-USDT-SWAP'


def book(t, seq):
    return dict(instId=INST, ctVal=1, time=t, T=t, seqId=seq,
                bids=[[100.,100]], asks=[[100.01,100]])


def fixture():
    bars=[dict(time=END-i*BAR, low=98, open=98, close=98.5,
               high=99, volume=2000, quote=200000) for i in range(97,0,-1)]
    bars[-1].update(open=101, high=102, close=100.1, volume=4000)
    src=dict(origin='original', before=initial(END), end=END, bars={'ONDO':bars},
             contracts={'ONDO':dict(instId=INST,ctVal=1,tick=.01,lot=1,minimum=1)},
             books={'ONDO':book(END+2000,1)})
    src['event']=advance(src['before'], END, src['bars'], Replay(src))[1][0]
    later=dict(decision_sha256=digest(src),placement_book=book(END+3000,2),
               entry_tape=dict(instId=INST, ctVal=1, complete=True, start_ms=END+3001,
                               end_ms=END+BAR-1, trades=[]))
    return dict(decision=src, observations=later), digest(src)


class CaptureTest(unittest.TestCase):
    def test_no_fill_and_duplicate(self):
        b,p=fixture()
        before=digest(b)
        r=capture(b,p)
        self.assertEqual(r['status'],'no_fill',r.get('reason'))
        self.assertEqual(r['packet']['sizing']['free_usdt'],5000)
        self.assertEqual(before,digest(b))
        self.assertEqual(capture(b,p,[r['candidate']])['reason'],'duplicate opportunity')

    def test_missing_original_or_changed_balance(self):
        b,p=fixture()
        b['decision']['before']['cash']=123
        self.assertIsNone(capture(b,p)['packet'])
        b,p=fixture()
        b['decision']['origin']='shadow'
        self.assertIsNone(capture(b,digest(b['decision']))['packet'])

    def test_unavailable_earlier_book_cannot_bypass_correlation(self):
        b,_=fixture()
        src=b['decision']
        src['bars']['AAA']=src['bars']['ONDO']
        src['contracts']['AAA']=dict(src['contracts']['ONDO'],instId='AAA-USDT-SWAP')
        src['books']['AAA']=dict(book(END+1500,1),instId='AAA-USDT-SWAP',
                                ctVal=2,bids=[[100.04,100]],asks=[[100.05,100]])
        for ct in (2,1):
            src['books']['AAA']['ctVal']=ct
            pin=digest(src)
            b['observations']['decision_sha256']=pin
            self.assertEqual(capture(b,pin)['status'],'unmatched')

    def test_prior_order_reserves_cash_and_slot(self):
        b,_=fixture()
        src=b['decision']
        bars=[row.copy() for row in src['bars']['ONDO']]
        for i,row in enumerate(bars[:-1]):
            row['close']=98.0+i%2
        src['bars']['AAA']=bars
        src['contracts']['AAA']=dict(src['contracts']['ONDO'],instId='AAA-USDT-SWAP')
        src['books']['AAA']=dict(book(END+1500,1),instId='AAA-USDT-SWAP',
                                bids=[[100.04,100]],asks=[[100.05,100]])
        pin=digest(src)
        b['observations']['decision_sha256']=pin
        result=capture(b,pin)
        self.assertEqual(result['status'],'no_fill',result.get('reason'))
        sizing=result['packet']['sizing']
        self.assertEqual(sizing['occupied'],1)
        self.assertAlmostEqual(sizing['free_usdt'],5000-9*100.04*1.0002)

    def test_event_must_replay(self):
        b,p=fixture()
        b['decision']['event']['at']+=1
        self.assertEqual(capture(b,digest(b['decision']))['reason'],'original event not reproduced')

    def test_gaps(self):
        for field in ('entry_tape','placement_book','decision_sha256'):
            b,p=fixture()
            del b['observations'][field]
            self.assertEqual(capture(b,p)['status'],'unknown')
        b,p=fixture()
        b['observations']['placement_book']['seqId']=1
        self.assertEqual(capture(b,p)['reason'],'book sequence')

    def test_fill_needs_exit_and_funding(self):
        b,p=fixture()
        obs=b['observations']
        obs['entry_tape']['trades']=[dict(T=END+3100,a=1,m=True,p=100,q=110)]
        self.assertEqual(capture(b,p)['status'],'filled_unvalued')
        obs['exit_book']=book(END+HOLD,3)
        obs['funding']=dict(instId=INST,ctVal=1,complete=True,start_ms=END+3100,
                            end_ms=END+HOLD,interval_ms=24*3600000,previous_due_ms=END,
                            next_due_ms=END+24*3600000,settlements=[])
        r=capture(b,p)
        self.assertEqual(r['status'],'closed_modeled',r.get('reason'))
        self.assertLess(r['comparison']['alternative_net_usdt'],0)
