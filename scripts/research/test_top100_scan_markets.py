from datetime import datetime, timezone
import unittest

from spot_discovery import iso
from spot_observations import KUCOIN, STEP, _kucoin_market, _kucoin_bar, intervals
from top100_runner_coverage import freeze
from top100_runner_early import missing_reason

NOW = datetime(2026,12,6,9,30,tzinfo=timezone.utc)
SLOT = int(NOW.timestamp())*1000
SPEC = dict(symbol='ASSET-USDT', baseCurrency='ASSET', quoteCurrency='USDT', enableTrading=True)
TICKER = dict(coin_id='real-asset',target_coin_id='tether',base='ASSET',target='USDT',
              market={'identifier':'kucoin'},is_stale=False,is_anomaly=False,last_fetch_at=iso(NOW))


class Sources:
    def __init__(self, ticker=TICKER):
        self.ticker = ticker
        self.candle_calls = []
    def get(self, root, path, params=None):
        if path == '/exchangeInfo':
            return {'symbols':[]}
        if path == '/public/instruments':
            return {'code':'0','data':[]}
        if path == '/api/v2/symbols':
            return {'code':'200000','data':[SPEC]}
        if path == '/coins/real-asset/tickers':
            assert params['exchange_ids']=='binance,okex,kucoin'
            return {'tickers':[self.ticker]}
        if path == '/api/v1/market/candles':
            assert root==KUCOIN
            self.candle_calls.append(params)
            return {'code':'200000','data':[[str(t//1000),'2','3','3','2','45','99']
                    for t in range(SLOT-15*STEP,SLOT,STEP)]}
        raise AssertionError(path)


class ScanMarketsTest(unittest.TestCase):
    def test_breakout_multi_failure_and_missing_are_distinct(self):
        from spot_discovery import okx_breakout_diagnostics
        market = dict(exchange='okx', base='TEST', quote='USDT', symbol='TEST-USDT')
        row = dict(candidateStatus='market_verified', intervals=dict(market=market))
        checks = dict(rank=True, relativeStrength=True, price=True, volume=True)
        result = okx_breakout_diagnostics([dict(row, breakoutChecks=c) for c in
            (checks, dict(checks, rank=False), dict(checks, rank=False, volume=False),
             dict(checks, price=None))])
        self.assertEqual((result['passed'],result['evaluated'],result['incomplete']), (1,3,1))
        self.assertEqual(result['failedByCondition']['rank'],2)
        self.assertEqual(result['soleFailure']['rank'],1)
        self.assertEqual(result['soleFailure']['volume'],0)

    def test_requires_fresh_both_sides_identity_and_current_active_instrument(self):
        for changed in [dict(coin_id='namesake'),dict(target_coin_id='usd-coin'),
                        dict(is_stale=True),dict(is_anomaly=True),dict(market={'identifier':'okex'})]:
            self.assertIsNone(_kucoin_market({'tickers':[dict(TICKER,**changed)]},
                              {SPEC['symbol']:SPEC},NOW,'real-asset','ASSET'))
        p = Sources(dict(TICKER,coin_id='wrong'))
        self.assertEqual(intervals(p,[dict(id='real-asset',symbol='asset',market_cap_rank=4)],{},NOW),{})
        self.assertEqual(p.candle_calls,[])

    def test_verified_fallback_returns_real_turnover_and_freezes_separate_venue(self):
        p, state = Sources(), {}
        rows = [dict(id='real-asset',symbol='asset',market_cap_rank=4)]
        found = intervals(p,rows,state,NOW)
        interval = found['real-asset']
        self.assertEqual(interval['market']['identitySource'],'coingecko-kucoin-ticker')
        self.assertEqual(state['observations']['series']['real-asset']['bars'][-1][-1],99)
        asset = dict(id='real-asset',rank=4,fresh=True,rankObservedAt=iso(NOW),intervals=interval)
        frozen = freeze(dict(observedAt=iso(NOW),assets=[asset]),SLOT,'rev')['assets']['real-asset']
        self.assertEqual((frozen['exchange'],frozen['symbol']),('kucoin','ASSET-USDT'))
        self.assertEqual(missing_reason('real-asset',dict(symbol=None),{},state,asset,SLOT),
                         'newMappingAfterFreeze')

    def test_incomplete_bar_and_zero_volume_remain_unknown(self):
        self.assertIsNone(_kucoin_bar([str(SLOT//1000),'2','3','3','2','45','99'],SLOT))
        m=dict(exchange='okx',symbol='A-USDT')
        series=dict(m,quote='USDT',bars=[[t,1,1,0] for t in range(SLOT-15*STEP,SLOT,STEP)])
        self.assertEqual(missing_reason('a',m,series,{}, {},SLOT),'zeroPriorQuoteVolume')
        series['bars'].pop()
        self.assertEqual(missing_reason('a',m,series,{}, {},SLOT),'incomplete15BarPanel')
