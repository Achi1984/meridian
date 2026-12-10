import copy
import unittest
from unittest.mock import patch

from btc_dca_replay import FEE, HOUR, SLIP, check_source, close_value, eligible, features, mark, request_add, replay, start_episode, summarize


class DCATest(unittest.TestCase):
    def setUp(self):
        self.t=32*HOUR
        self.bars={i*HOUR:(100,103,97,100) for i in range(34)}

    def example(self,side=1):
        p=start_episode(self.t-HOUR,100,100-side*2,side,FEE,SLIP)
        self.bars[self.t-HOUR]=(100-side,103,97,100-side*.5)
        self.bars[self.t]=(100-side*.4,103,97,100)
        return p

    def test_symmetric_confirmed_pullback_and_no_future_feature(self):
        for side in (-1,1):
            p=self.example(side)
            self.assertTrue(eligible(self.t,self.bars,p,'pullback'))
            old=features(self.t,self.bars,side)
            self.bars[self.t]=(self.bars[self.t][0],150,90,120)
            self.assertEqual(old,features(self.t,self.bars,side))
            a=p['arms']['pullback']
            request_add(a,p,'pullback',self.t,self.bars,FEE,SLIP,None)
            self.assertEqual(a['request']['status'],'filled')
            self.assertLessEqual(a['add']['plannedStopRisk'],5+1e-8)
            self.assertLessEqual(a['add']['starterMarketNotional']+a['addNotional'],500+1e-8)
            self.assertAlmostEqual(a['add']['starterMarkedNet'],close_value(a['starter'],self.bars[self.t][0],side,FEE,SLIP))

    def test_gap_and_excess_combined_risk(self):
        p=self.example()
        a=p['arms']['pullback']
        saved=copy.deepcopy(a)
        request_add(a,p,'pullback',self.t,self.bars,FEE,SLIP,'gapStop')
        self.assertIsNone(a['addLot'])
        self.assertEqual(a['request']['reason'],'gapStop')
        saved['starter']['funding']=-.51
        request_add(saved,p,'pullback',self.t,self.bars,FEE,SLIP,None)
        self.assertEqual(saved['request']['reason'],'combinedStopRisk')
        self.assertIsNone(saved['addLot'])

    def test_equal_starter_and_costed_nets(self):
        p=self.example()
        mark(p,self.t,101,FEE,SLIP)
        a,b=p['arms']['pullback'],p['arms']['winner']
        self.assertEqual(a,b)
        qty=a['starter']['qty']
        expected=qty*(101*(1-SLIP)-100*(1+SLIP)-FEE*(101*(1-SLIP)+100*(1+SLIP)))
        self.assertAlmostEqual(a['totalNet'],expected)
        self.assertEqual(summarize([p],'winner')['open'],1)
        self.assertEqual(summarize([p],'winner')['realized'],0)

    def test_winner_requires_confirmed_threshold_at_both_boundaries(self):
        for side in (-1,1):
            p=self.example(side)
            self.bars[self.t-HOUR]=(100,103,97,100+side*2)
            a=p['arms']['winner']
            request_add(a,p,'winner',self.t,self.bars,FEE,SLIP,None)
            self.assertEqual(a['request']['reason'],'openPriceNoLongerEligible')

    def test_missing_data_fails_closed(self):
        with self.assertRaisesRegex(ValueError,'candle'):
            check_source({}, {}, self.t,self.t+HOUR)

    def test_existing_lot_pays_funding_on_regime_exit(self):
        bars = {i*HOUR:(100,101,99,100) for i in range(-720,2)}
        # Enter at -1h (build the necessary warmup), then receive funding at 0h.
        bars[-721*HOUR] = (100,101,99,100)
        rates={0:.001}
        def direction(history,t):
            return {'direction':1 if t<0 else 0}
        with patch('btc_dca_replay.regime',side_effect=direction), patch('btc_dca_replay.setup',return_value=(95,'')), patch('btc_dca_replay.trail',return_value=95):
            result=replay(bars,rates,-HOUR,HOUR)
        ep,=result['episodes']
        self.assertEqual(ep['exitReason'],'regimeAtOpen')
        for arm in ep['arms'].values():
            lot=arm['starter']
            self.assertAlmostEqual(lot['funding'],-.1*lot['qty'])
            self.assertEqual(arm['addNet'],0)
        self.assertEqual(ep['arms']['pullback']['marks'],ep['arms']['winner']['marks'])
