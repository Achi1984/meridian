import unittest
from unittest.mock import patch
from gate import recovery,restart,stamp,timedelta,screen,scanner,LIMIT
T=stamp("2026-12-26T14:00:00Z")
def event(seconds=1200,status=200,valid=29):
    return dict(at=(T-timedelta(seconds=seconds)).isoformat(),status=status,valid=valid)
def decide(rows,lock=True,ledger=True):
    return restart(T,rows,lock_held=lock,ledger_complete=ledger)
def bar(i):
    return dict(startAt=(T-timedelta(minutes=15-5*i)).isoformat(),endAt=(T-timedelta(minutes=10-5*i)).isoformat(),
                openQuote=2,closeQuote=2,volumeQuote=3,source='okx',quoteCurrency='USDT')
def row():
    band=dict(startAt=bar(0)['startAt'],endAt=T.isoformat(),openQuote=2,closeQuote=2,volumeQuote=9,
              symbol='ETH-USDT',exchange='okx',quoteCurrency='USDT',source='okx',bars=[bar(i) for i in range(3)])
    market=dict(symbol='ETH-USDT',base='ETH',quote='USDT',exchange='okx',identitySource='okx',observedAt=T.isoformat())
    return dict(fresh=True,symbol='eth',observedAt=T.isoformat(),metrics={'priceUsd':2},candidateStatus='market_verified',
                intervals=dict(market=market,fifteenMinute=band,status='available',observedAt=T.isoformat()))
@patch('gate.clock',return_value=T)
class Tests(unittest.TestCase):
    def test_instance(self,_):
        boot=dict(at=event(2500)['at'],instance='A')
        self.assertEqual(recovery(T,[],None),'unknown')
        self.assertEqual(recovery(T,[dict(event(),instance='B')],boot),'overdue')
        self.assertEqual(recovery(T,[dict(event(2600),instance='A')],boot),'overdue')
        self.assertEqual(recovery(T,[dict(event(),instance='A')],boot),'observed_after_boot')
    def test_quota(self,_):
        self.assertEqual(decide([event(i*1200) for i in range(72,0,-1)]),'cycle_due')
        self.assertEqual(decide([event(1200),event(1)]),'stop_overlap')
        self.assertEqual(decide([event(1199)]),'wait')
    def test_missing(self,_):
        self.assertEqual(decide([],False),'stop_no_lock')
        self.assertEqual(decide([]),'stop_no_history')
        self.assertEqual(decide([event()],True,False),'stop_no_history')
    def test_status(self,_):
        for status in (401,403,429):
            self.assertEqual(decide([event(status=status)]),'stop_http')
        for status in (0,-1,500):
            self.assertEqual(decide([event(status=status)]),'retry_due')
        self.assertEqual(decide([event(valid=0)]),'stop_coverage')
        self.assertEqual(decide([event(status=-2)]),'stop_schema')
    def test_time(self,clock):
        clock.return_value=LIMIT-timedelta(seconds=15)
        self.assertEqual(restart(clock.return_value,[],lock_held=True,ledger_complete=True),'stop_cutoff')
        self.assertRaises(ValueError,restart,LIMIT,[],lock_held=True,ledger_complete=True)
    def test_freshness(self,_):
        x=row()
        self.assertEqual(screen(x,T,T),'complete')
        self.assertEqual(screen(x,T+timedelta(seconds=601),T),'lag')
        x['fresh']=False
        self.assertEqual(screen(x,T,T),'stale')
    def test_guard(self,_):
        x=row()
        band=x['intervals']['fifteenMinute']
        band['volumeQuote']=1
        self.assertEqual(screen(x,T,T),'aggregate')
        band['bars'][0]['volumeQuote']=0
        self.assertEqual(screen(x,T,T),'invalid_bar')
        band['bars'].pop()
        self.assertEqual(screen(x,T,T),'gap')
        x['intervals']['market']['exchange']='other'
        self.assertEqual(screen(x,T,T),'mapping')
    def test_snapshot(self,_):
        spot=dict(observedAt=T.isoformat(),assets=[dict(id=str(i),rank=i,**row()) for i in range(1,1001)])
        spot['assets'][1]['intervals']=None
        self.assertEqual(scanner(spot,T)[1],dict(complete=999,malformed=1))
        spot['assets'][0]['rank']=2
        self.assertEqual(scanner(spot,T)[0],{})
