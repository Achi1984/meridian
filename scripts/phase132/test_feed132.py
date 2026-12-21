import unittest
from unittest.mock import patch
from feed132 import DAY, HOUR, MINUTE, COINS, collect, daily, opening, funding

T = 1797811200000
BASKET = list(COINS)+['C'+str(i) for i in range(25)]


def table(k):
    return {'date':'20260906','source':'fixture','members':dict.fromkeys(BASKET)}


class Public:
    def now(self):
        return T+10*MINUTE

    def instruments(self):
        return {c:c+'-USDT-SWAP' for c in BASKET+['BTC']}

    def _get(self, path, instId, after, limit, bar=None):
        if path=='market/history-candles' and bar=='1m' and after==T+MINUTE:
            return [[T,101,103,97,99,10,10,1010,'1']]
        if path=='market/candles' and bar=='1Dutc' and after==T-DAY:
            out=[]
            for j in range(1,202):
                v=500-j
                out.append([after-j*DAY,v,v+.25,v-.25,v,1,1,10000000,'1'])
            if instId=='LINK-USDT-SWAP':
                out[0][7]=20000000
            return out
        if path=='public/funding-rate-history' and after==T+1:
            return [dict(fundingTime=T-i*8*HOUR,instId=instId,
                         realizedRate='.0001' if i<3 else '-.025') for i in range(4)]
        raise AssertionError((path,instId,after,limit,bar))


class Observations(unittest.TestCase):
    def test_decision_lag(self):
        with patch('feed132.OKX',Public),patch('feed132.cap',table):
            opens,rates,signals,phase,detail=collect(T,{'ETH'})
        self.assertEqual(opens,dict.fromkeys(COINS,101.))
        self.assertEqual(set(rates),{'ETH'})
        self.assertAlmostEqual(rates['ETH'],.0003)
        self.assertEqual(signals,[(-20000000,'LINK',1)])
        self.assertEqual(phase,'bull')
        self.assertEqual(detail['day'],T-DAY)
        self.assertEqual(detail['asof'],'2026-12-19')
        self.assertEqual(detail['count'],len(BASKET))

    def test_no_breadth(self):
        with patch('feed132.OKX',Public),patch('feed132.cap',side_effect=ValueError):
            opens,rates,_,phase,d=collect(T,{'ETH'})
        self.assertEqual(phase,'unknown')
        self.assertIn('cap',d['missing'])
        self.assertEqual(opens['ETH'],101)
        self.assertIn('ETH',rates)

    def test_cutoff(self):
        for t in (T+DAY,T+MINUTE):
            with patch('feed132.OKX',Public),self.assertRaises(ValueError):
                collect(t,set())

    def test_no_gap_or_duplicate_funding(self):
        f=Public()
        rows=f._get('public/funding-rate-history','ETH',T+1,30)
        for bad in (rows[1:],rows[:-1],rows[:1]+rows[2:],rows+[rows[1]]):
            with patch.object(f,'_get',return_value=bad),self.assertRaises(ValueError):
                funding(f,'ETH',T)

    def test_no_execution_on_fake_print(self):
        f=Public()
        for bad in ([T,100,100,100,100,0,0,0,'1'],
                    [T,100,100,100,100,1,1,100,'0'],
                    [T-MINUTE,100,100,100,100,1,1,100,'1']):
            with patch.object(f,'_get',return_value=[bad]),self.assertRaises(ValueError):
                opening(f,'ETH',T)

    def test_reject_future_or_invalid_bar(self):
        f=Public()
        for bad in ([T,100,100,100,100,1,1,100,'1'],
                    [T-DAY,100,100,100,100,1,1,100,'0'],
                    [T-DAY,100,100,100,110,1,1,100,'1']):
            with patch.object(f,'_get',return_value=[bad]),self.assertRaises(ValueError):
                daily(f,'ETH',T)
