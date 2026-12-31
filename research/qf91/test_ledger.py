"""Small synthetic paper journals. No network, orders or account writes."""
import unittest
from unittest.mock import patch
import ledger

S=ledger.STEP
T=1797843600000


def example():
    row=dict(at=T,qty=10.,entry=100.,entry_fee=.7,funding=0.)
    end=T+4*S
    entry=dict(row,action='entry')
    exit=dict(row,action='exit',exit_time=end,price=101.,gross=10.,exit_fee=.707,funding=-.1,net=8.693)
    batches=[(T+S,'a',[entry]),(end+S,'b',[exit])]
    state=dict(start=T,minutes=120,market='ALGO-USDT-SWAP',version='V12.61',mode='paper',
               live=False,initial=1000,next=end+S,observed_until=end+S,position=None,closed=1,
               net=8.693,cash=1008.693,equity=1008.693)
    return state,batches


def wld():
    p=100.05
    x=p*.98*(1-.0005)
    q=100/p
    gross=q*(p*.98-100)
    fees=q*(p+x)*.0008
    costs=gross-q*(x-p)
    net=gross-costs-fees
    r=dict(entry_ms=T,signal_ms=T,gate=True,signal_observed_ms=T+1,side=1,
           entry_fill=p,exit_fill=x,exit_bar_ms=T,entry_receipt_ms=T+S,
           exit_receipt_ms=T+S,reason='stop',gross=gross,slippage=costs,
           fees=fees,funding_paid=0,net=net)
    rules=dict(prior_bars=48,bar_minutes=30,initial_usdt=1000,stake_usdt=100,
               fee_per_side=.0008,impact_per_side=.0005,stop_pct=2,target_pct=6,max_hold_hours=24)
    baseline=dict(ledger=[r],position=None,trades=1,net=net,fees=fees,slippage=costs,
                  funding_paid=0,total_funding_paid=0)
    return dict(schema=1,mode='forward_paper',orders_placed=False,instrument='WLD-USDT-SWAP',
                rules=rules,accounts=dict(baseline=baseline),observed_ms=T+S,next_ms=T+S,start_ms=T)


class TestLedger(unittest.TestCase):
    def test_signed_funding(self):
        rows,held=ledger.algo(120,*example(),'sha')
        self.assertIsNone(held)
        self.assertAlmostEqual(rows[0]['net'],8.693)
        self.assertEqual(rows[0]['funding'],-.1)

    def test_missing_duplicate_and_bad_clock(self):
        state,b=example()
        for bad in [b[:1],b[1:],b*2,b[::-1],[(T,'a',b[0][2]),b[1]]]:
            with self.assertRaises(ValueError):
                ledger.algo(120,state,bad,'sha')

    def test_cost_and_identity(self):
        state,b=example()
        for bad in [dict(state,net=9),dict(state,live=True),dict(state,minutes=240)]:
            with self.assertRaises(ValueError):
                ledger.algo(120,bad,b,'sha')
        b[1][2][0]['entry_fee']=0
        with self.assertRaises(ValueError):
            ledger.algo(120,state,b,'sha')

    def test_open_remains_open(self):
        state,b=example()
        state.update(next=T+S,observed_until=T+S,position=b[0][2][0],
                     closed=0,net=0,cash=999.3,equity=998.6,mark=100)
        rows,held=ledger.algo(120,state,b[:1],'sha')
        self.assertEqual((rows,held['start']),([],T))
        self.assertNotIn('net',held)

    def test_same_wld_bar(self):
        rows,_=ledger.wld(wld(),'sha')
        self.assertEqual((rows[0]['end'],rows[0]['known']),(T+S,T+S))
        self.assertEqual(rows[0]['exit_bar_ms'],T)

    def test_wld_inconsistent(self):
        for k,bad in [('exit_receipt_ms',T),('side',True),('slippage',0.),('exit_fill',99.)]:
            data=wld()
            data['accounts']['baseline']['ledger'][0][k]=bad
            with self.assertRaises(ValueError):
                ledger.wld(data,'sha')

    def test_pinned_commits(self):
        calls=[]
        def get(path):
            calls.append(path)
            if path.startswith('branches/'):
                return dict(commit=dict(sha='a'*40))
            if path.startswith('git/trees/'):
                return dict(truncated=False,tree=[dict(path='events/123-1.json')])
            return [dict(commit=dict(message='ALGO 120m paper checkpoint 123',
                                     committer=dict(date='2026-12-30T00:00:00Z')))]
        with patch.object(ledger,'api',get),patch.object(ledger,'raw',return_value=[]):
            _,batches,sha=ledger.source(120)
        self.assertTrue(all(sha in c for c in calls[1:]))
        self.assertEqual(batches[0][0]%1000,999)
