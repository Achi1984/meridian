"""Model failure injection. No credentials or exchange calls."""
from datetime import datetime,timezone,timedelta,date
from dataclasses import asdict
import json,unittest
import numpy as np
from inputs import Signal
from account import simulate
from wall import Guard,breach,corr,size

NOW=datetime(2025,1,1,tzinfo=timezone.utc)

def synthetic(coin='X',offset=0,jump=1.,when=60,tail=7200):
    p=np.ones(7201)
    p[when:]=jump
    return Signal(coin,NOW.date()+timedelta(days=offset),1e5,.1,p,np.zeros(7201),
                  {'fixed':(tail,p[tail],'time')})

class Failures(unittest.TestCase):
    def setUp(self):
        self.guard=Guard()

    def order(self,key='one',stamp=NOW):
        return self.guard.reserve(key,10,NOW,stamp,1.10)

    def test_flash_crash_adverse_short_squeeze(self):
        # A downward flash crash benefits a short. Rebound through its stop is adverse.
        crash=synthetic(jump=.5)
        self.assertGreater(simulate([crash],{},'fixed',False,10)[0]['net'],0)
        shock=synthetic(jump=25)
        shock.stops['fixed']=(60,25,'stop')
        result,closed=simulate([shock,synthetic(offset=1)],{},'fixed',False,10)
        self.assertEqual(result['liquidations'],1)
        self.assertTrue(result['halted'])
        self.assertEqual(result['halted_entries'],1)
        self.assertGreater(closed[0]['penalty'],0)
        self.assertEqual(closed[0]['minutes'],60)

    def test_stale_feed(self):
        self.assertEqual(self.order(stamp=NOW-timedelta(seconds=60)),'stale')
        self.assertEqual(self.order(stamp=NOW+timedelta(seconds=1)),'stale')
        self.assertFalse(self.guard.orders)

    def test_duplicate_after_restart(self):
        self.assertEqual(self.order(),'reserved')
        self.guard=Guard(**json.loads(json.dumps(asdict(self.guard))))
        self.assertEqual(self.order(),'duplicate')

    def test_missed_stop(self):
        self.order()
        self.assertEqual(self.guard.fill('one',10,0),'reconcile')
        self.assertEqual(self.order('two'),'halt')

    def test_timeout(self):
        self.order()
        self.guard.timeout('one')
        self.assertEqual(self.order(),'halt')
        self.assertEqual(self.guard.orders['one']['state'],'unknown')

    def test_timezone(self):
        self.assertEqual(self.order(stamp=NOW.replace(tzinfo=None)),'time')
        self.assertEqual(self.order(stamp=NOW.astimezone(timezone(timedelta(hours=1)))),'time')

    def test_partial_fill(self):
        self.order()
        for q,state in [(3,'partial'),(3,'partial'),(10,'filled')]:
            self.assertEqual(self.guard.fill('one',q,q),state)
        self.assertEqual(self.guard.orders['one']['filled'],10)
        self.assertEqual(self.guard.fill('one',11,11),'reconcile')

class Limits(unittest.TestCase):
    def test_kill_and_stop(self):
        g=Guard()
        self.assertEqual(g.reserve('x',10,NOW,NOW,None),'invalid')
        self.assertEqual(g.reserve('x',10,NOW,NOW,1,True),'halt')
        self.assertEqual(g.reserve('x',10,NOW,NOW,1),'halt')

    def test_budget(self):
        for equity,scale in [(1000,1),(950,.5),(900,.25),(850,0)]:
            n=size(equity,1000,0,0,.1,.001,1)
            self.assertAlmostEqual(n*.1021,equity*.005*scale)
        self.assertEqual(size(1000,1000,15,0,.1,.001,1),0)
        self.assertEqual(size(1000,1000,0,1000,.1,.001,1),0)
        self.assertEqual(size(1000,1000,0,0,float('nan'),.001,1),0)

    def test_daily_peak(self):
        self.assertEqual(int(breach(970,1000,1000,0)),1)
        self.assertEqual(int(breach(850,1000,900,0)),2)
        r,t=simulate([synthetic(jump=1.8),synthetic(offset=1)],{},'fixed',False,10)
        self.assertEqual((r['day_halts'],r['n']),(1,2))
        self.assertEqual(t[0]['reason'],'day')
        r,t=simulate([synthetic(jump=5),synthetic(offset=1)],{},'fixed',False,10)
        self.assertEqual(t[0]['reason'],'peak')
        self.assertTrue(r['halted'])

    def test_correlation(self):
        a,b=synthetic(),synthetic('B')
        history={(c,NOW.date()-timedelta(days=i)):100+i for i in range(1,32) for c in ('X','B')}
        self.assertAlmostEqual(corr(history,'X','B',NOW.date()),1)
        self.assertEqual(simulate([a,b],history,'fixed',False,10)[0]['correlation'],1)
        self.assertEqual(simulate([a,b],{},'fixed',False,10)[0]['missing_corr'],1)

    def test_funding_exit_only_and_ledger(self):
        s=synthetic(tail=80)
        s.funding[80]=.001
        s.funding[81:]=.04
        r,trades=simulate([s],{},'fixed',False,10)
        self.assertAlmostEqual(r['net'],-.001*trades[0]['amount'])
        self.assertAlmostEqual(r['net'],trades[0]['funding']-trades[0]['fees'])

    def test_stop_gap(self):
        s=synthetic()
        s.stops['fixed']=(3,1.25,'stop')
        r,trades=simulate([s],{},'fixed',False,10)
        self.assertEqual(r['over_plan'],1)
        self.assertAlmostEqual(r['net'],trades[0]['amount']*(-.25-.00225))
