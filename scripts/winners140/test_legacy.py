import json
import unittest
from legacy import FILES, audit, report, render

NOW = 1797881568486


def read(d, index=0, now=NOW):
    raw = json.dumps(d)
    entry = dict(raw=raw,blob_sha=audit.blob_sha(raw))
    r = report({FILES[index]:entry},now)
    return r[0 if index==0 else 4]


def swap():
    t = dict(entryBar=NOW-30000,exitBar=NOW-20000,entry=100,exit=90,
             fees=dict(compound=.095),funding=dict(compound=-.3),
             net=dict(compound=9.605),unverifiedFundingHours=[])
    a = dict(balance=1009.605,equity=1009.605,peak=1009.605,drawdown=.01,closed=1)
    return dict(instrument='BTC-USDT-SWAP',version=1,phase='running',
                start=NOW-60000,asOf=NOW,cursor=NOW-1000,
                bots=dict(Short=dict(trades=[t],position=None,compound=a)))


def spot():
    quote = dict(bookTimeMs=NOW-200000,instrument='A-USDT',quote='USDT',status='observed',
                 ordersSent=0,evaluation='same_snapshot_paper',feeBpsAssumption='20',
                 budget='100',unspentQuote='0',buyBase='100',buyFeeBase='.2',
                 unsellableBaseDust='0',sellBase='99.8')
    trade = dict(entryAt=quote['bookTimeMs'],entryQuote=quote,costUSDT='100',sellBase='99.8',
                 lastExitQuote=dict(at=NOW-500,netUSDT='100.798',grossUSDT='101',
                                    fullSizeBase='99.8'),eventId='A1',symbol='A-USDT')
    return dict(asOf=NOW,startedAt=NOW-240000,closed=[],cashUSDT='900',runnerCoverage={},
                feeBpsPerSide='20',positions={'A-USDT':trade})


class LegacyTest(unittest.TestCase):
    def test_future_exit(self):
        d=swap()
        d['bots']['Short']['trades'][0]['exitObservedAt']=NOW+1
        self.assertEqual(read(d)['health'],'invalid')

    def test_fee_and_funding(self):
        r=read(swap())
        self.assertAlmostEqual(r['total_net_usdt'],9.605)
        self.assertAlmostEqual(r['covered_stress_usdt'],9.51)
        self.assertFalse(r['eligible'])

    def test_unverified_funding_is_not_zero(self):
        d=swap()
        t=d['bots']['Short']['trades'][0]
        del t['unverifiedFundingHours']
        r=read(d)
        self.assertIsNone(r['total_net_usdt'])
        self.assertIsNone(r['covered_realized_usdt'])
        self.assertEqual(r['covered_closed'],0)
        t['fees']['compound']=.2
        self.assertEqual(read(d)['health'],'invalid')

    def test_open_quote_and_age(self):
        d=spot()
        self.assertAlmostEqual(read(d,1)['total_net_usdt'],.798)
        d['positions']['A-USDT']['lastExitQuote']['at']=NOW-60001
        self.assertIsNone(read(d,1)['total_net_usdt'])
        self.assertEqual(read(d,1)['realized_net_usdt'],0)
        self.assertEqual(read(d,1,NOW+3600001)['health'],'stale')
        self.assertEqual(read(d,1,NOW-1)['health'],'invalid')

    def test_settlement_and_duplicate(self):
        d=spot()
        t=d['positions'].pop('A-USDT')
        t.update(exitAt=NOW-500,netPnlUSDT='.798')
        d.update(closed=[t],cashUSDT='1000.798')
        self.assertAlmostEqual(read(d,1)['realized_net_usdt'],.798)
        d.update(closed=[t,t],cashUSDT='1001.596')
        self.assertEqual(read(d,1)['health'],'invalid')

    def test_invalid_fees_and_missing_source(self):
        d=spot()
        d['positions']['A-USDT']['entryQuote']['buyFeeBase']=0
        self.assertEqual(read(d,1)['health'],'invalid')
        r=report({FILES[0]:dict(raw=json.dumps(swap()),blob_sha='0'*40)},NOW)
        self.assertEqual(r[0]['health'],'invalid')
        self.assertEqual(r[4]['health'],'missing')
        self.assertEqual(len(r),7)
        self.assertIn('ungültig',render(r))
