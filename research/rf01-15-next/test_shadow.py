"""Synthetic adversarial tests; no data/network/account integrations."""
from datetime import datetime, timedelta, timezone
from copy import deepcopy
import unittest
from shadow import replay, PASS, WARN, KILL, UNAVAILABLE


def fixture(side='LONG'):
    scope=dict(asset_id='SYNTH-ASSET',instrument_id='SYNTH-ASSET-PERP',venue='SYNTH-VENUE',side=side,
               portfolio_id='SYNTH-PORTFOLIO',strategy_id='candidate',account_id='account',
               candidate_position_id='candidate-position')
    start=datetime(2026,5,12,tzinfo=timezone.utc)
    def series(scale):
        return [dict(period_end=(start+timedelta(days=i)).isoformat(),
                     known_at=(start+timedelta(days=i,minutes=1)).isoformat(),
                     signed_return=scale*(i%5-2)*.01) for i in range(21)]
    def envelope(**kwargs):
        return dict(scope,unit='USDT',source='synthetic only',source_sha256='0'*64,
                    event_at='2026-06-01T11:59:30Z',known_at='2026-06-01T12:00:00Z',**kwargs)
    pos=dict(portfolio_id=scope['portfolio_id'],account_id='account',venue=scope['venue'],
             position_id='another-position',risk_id='another-position',asset_id='SYNTH-OTHER',instrument_id='SYNTH-OTHER-PERP',strategy_id='other',
             side='SHORT',unit='USDT',stressed_loss_usdt=2)
    return dict(scope,synthetic_only=True,decision_at='2026-06-01T12:00:00Z',
      liquidation=envelope(exchange_reported=True,observed_position_id=scope['candidate_position_id'],
                mark=100,liquidation_price=80 if side=='LONG' else 120,
                liquidated_usdt=1,observed_volume_usdt=100,oi_change=.02),
      sizing=envelope(equity_usdt=1000,risk_fraction=.02,stop_distance=.05,free_cash_usdt=1000,free_cash_before_pending_reserves=True),
      returns=dict(envelope(candidate_strategy_id='candidate',candidate=series(1),
                 comparators_complete=True,comparators=[dict(strategy_id='other',points=series(-1))],
                 benchmark_id='benchmark',benchmark=series(2)),event_at='2026-06-01T00:00:00Z'),
      funding=envelope(expected_signed_funding_usdt=-.2,holding_horizon_hours=24,forecast_start_at="2026-06-01T12:00:00Z",forecast_end_at="2026-06-02T12:00:00Z",candidate_quantity=1),
      order_book=envelope(depth_side='BUY' if side=='LONG' else 'SELL',depth_complete=True,
                levels=[[100,1],[101 if side=='LONG' else 99,3]],best_bid=99.8 if side=='LONG' else 100,best_ask=100 if side=='LONG' else 100.2,candidate_quantity=1,max_slippage_fraction=.01),
      edge=envelope(holding_horizon_hours=24,forecast_start_at="2026-06-01T12:00:00Z",forecast_end_at="2026-06-02T12:00:00Z",candidate_quantity=1,gross_edge_basis="MID_TO_MID_BEFORE_EXECUTION_AND_FUNDING",entry_reference_mid=99.9 if side=="LONG" else 100.1,probability=.7,gross_gain_usdt=10,gross_loss_usdt=5,entry_fee_usdt=.1,exit_fee_usdt=.1,exit_spread_and_slippage_usdt=.1),
      drawdown=envelope(peak_equity_usdt=1000),
      portfolio=envelope(risk_fraction=.02,coverage_complete=True,pending_orders_complete=True,pending_reserves_complete=True,positions=[pos,deepcopy(pos)],pending_orders=[],pending_reserves=[]),
      unlock=envelope(verdict=PASS,externally_validated=True),
      regime=envelope(verdict=PASS,externally_validated=True))


class ShadowTests(unittest.TestCase):
    def assert_blocked(self,snapshot,rf,verdict):
        result=replay(snapshot)
        self.assertEqual(result[rf]['verdict'],verdict,result)
        self.assertFalse(result['RF15']['eligible_for_research'])
        self.assertFalse(result['RF15']['execution_authorized'])
        self.assertFalse(result['execution_authorized'])
        self.assertFalse(result['actual_pnl_available'])
        return result

    def test_complete_replay_long_and_short(self):
        for side in ('LONG','SHORT'):
            with self.subTest(side=side):
                result=replay(fixture(side))
                for i in range(6,16):self.assertEqual(result[f'RF{i:02d}']['verdict'],PASS,result)
                self.assertFalse(result['execution_authorized'])
                self.assertFalse(result['actual_pnl_available'])
                self.assertTrue(result['RF15']['eligible_for_research'])
                self.assertAlmostEqual(result['RF06']['distance_fraction'],.2)
                self.assertTrue(result['RF06']['synthetic_hypothetical_candidate'])
                self.assertFalse(result['RF06']['actual_exchange_receipt'])
                self.assertAlmostEqual(result['RF08']['correlations']['other'],-1)
                self.assertAlmostEqual(result['RF09']['descriptive_beta'],.5)
                self.assertFalse(result['RF09']['hedge_instruction'])
                self.assertAlmostEqual(result['RF12']['modeled_base_net_usdt'],4.9)
                self.assertAlmostEqual(result['RF12']['modeled_double_adverse_net_usdt'],4.3)
                self.assertEqual(result['RF14']['unique_positions'],1)
                self.assertEqual(result['RF14']['duplicates_collapsed'],1)
                self.assertAlmostEqual(result['RF14']['remaining_stressed_budget_usdt'],11.8)

    def test_lock_and_synthetic_gate(self):
        for key,val in (('decision_at','2027-01-01T00:00:00Z'),('synthetic_only',False),('synthetic_only',1)):
            f=fixture();f[key]=val
            self.assert_blocked(f,'RF15',UNAVAILABLE)

    def test_liquidation(self):
        for key,val,verdict in [('liquidation_price',96,WARN),('liquidation_price',100,KILL),
             ('observed_position_id','another-position',UNAVAILABLE),('liquidated_usdt',101,UNAVAILABLE)]:
            f=fixture();f['liquidation'][key]=val
            self.assert_blocked(f,'RF06',verdict)
        f=fixture();f['liquidation'].update(liquidated_usdt=10,oi_change=-.1)
        self.assert_blocked(f,'RF06',WARN)

    def test_signed_correlation_and_alignment(self):
        f=fixture();f['returns']['comparators'][0]['points']=deepcopy(f['returns']['candidate'])
        self.assert_blocked(f,'RF08',KILL)
        for value in ('2026-06-01T12:00:01Z','2026-05-01T00:00:00Z'):
            f=fixture();f['returns']['comparators'][0]['points'][-1]['known_at']=value
            self.assert_blocked(f,'RF08',UNAVAILABLE)
        f=fixture();f['returns']['comparators'][0]['points'].pop(1)
        self.assert_blocked(f,'RF08',UNAVAILABLE)
        f=fixture();f['returns']['comparators']=[]
        self.assert_blocked(f,'RF08',UNAVAILABLE)
        f=fixture();f['returns']['benchmark'][0]['signed_return']=float('nan')
        self.assert_blocked(f,'RF09',UNAVAILABLE)

    def test_cost_stress_and_funding(self):
        f=fixture();f['funding']['expected_signed_funding_usdt']=-3
        self.assert_blocked(f,'RF12',KILL)
        f=fixture();f['funding']['expected_signed_funding_usdt']=-8
        self.assert_blocked(f,'RF10',KILL)
        f=fixture();f['funding']['expected_signed_funding_usdt']=.2
        r=replay(f)['RF12']
        self.assertAlmostEqual(r['modeled_base_net_usdt'],5.3)
        self.assertAlmostEqual(r['modeled_double_adverse_net_usdt'],4.9)
        f=fixture();f['funding']['holding_horizon_hours']=8
        self.assert_blocked(f,'RF10',UNAVAILABLE)
        f=fixture();del f['edge']['holding_horizon_hours']
        self.assert_blocked(f,'RF12',UNAVAILABLE)
        for bad in (True,float('inf'),-.1):
            f=fixture();f['edge']['exit_fee_usdt']=bad
            self.assert_blocked(f,'RF12',UNAVAILABLE)

    def test_liquidity_and_slippage(self):
        for update,verdict in [({'candidate_quantity':5},KILL),
             ({'levels':[[100,.5],[110,1]]},KILL),({'levels':[[100,1],[100,1]]},UNAVAILABLE),
             ({'depth_side':'SELL'},UNAVAILABLE),({'depth_complete':False},UNAVAILABLE),
             ({'event_at':'2026-06-01T11:58:59Z'},UNAVAILABLE),
             ({'known_at':'2026-06-01T12:00:01Z'},UNAVAILABLE)]:
            f=fixture();f['order_book'].update(update)
            self.assert_blocked(f,'RF11',verdict)

    def test_size_cap_and_drawdown(self):
        f=fixture();f['sizing']['free_cash_usdt']=50
        self.assert_blocked(f,'RF07',KILL)
        f=fixture();f['drawdown']['peak_equity_usdt']=1100
        self.assert_blocked(f,'RF13',WARN)
        f=fixture();f['edge']['gross_loss_usdt']=25
        self.assert_blocked(f,'RF07',KILL)
        f=fixture();f['drawdown']['peak_equity_usdt']=999
        self.assert_blocked(f,'RF13',UNAVAILABLE)

    def test_deduplicated_budget_and_conflicts(self):
        f=fixture();f['portfolio']['positions'][1]['stressed_loss_usdt']=3
        self.assert_blocked(f,'RF14',UNAVAILABLE)
        f=fixture();f['portfolio']['positions'][1].update(position_id='third-position',risk_id='third-position')
        self.assertEqual(replay(f)['RF14']['duplicates_collapsed'],0)
        self.assertAlmostEqual(replay(f)['RF14']['remaining_stressed_budget_usdt'],9.8)
        f['portfolio']['risk_fraction']=.006
        self.assert_blocked(f,'RF14',KILL)
        f=fixture();f['portfolio']['coverage_complete']=False
        self.assert_blocked(f,'RF14',UNAVAILABLE)
        f=fixture();f['portfolio']['positions'][0]['position_id']='candidate-position'
        self.assert_blocked(f,'RF14',UNAVAILABLE)

    def test_quote_basis_and_spread(self):
        f=fixture();f['order_book']['best_bid']=98
        f['edge']['entry_reference_mid']=99
        self.assert_blocked(f,'RF11',KILL)
        f=fixture();f['order_book']['best_ask']=99.9
        self.assert_blocked(f,'RF11',UNAVAILABLE)
        f=fixture();del f['order_book']['best_bid']
        self.assert_blocked(f,'RF11',UNAVAILABLE)
        for field in ('gross_edge_basis','entry_reference_mid','exit_spread_and_slippage_usdt','candidate_quantity'):
            f=fixture();del f['edge'][field]
            self.assert_blocked(f,'RF12',UNAVAILABLE)
        f=fixture();f['funding']['candidate_quantity']=2
        self.assert_blocked(f,'RF10',UNAVAILABLE)
        r=replay(fixture())['RF11']
        self.assertAlmostEqual(r['entry_spread_usdt'],.1)
        self.assertEqual(r['entry_depth_slippage_usdt'],0)

    def test_forecast_window_cutoff_and_misalignment(self):
        for field,value in [('forecast_start_at','2026-06-01T13:00:00Z'),('forecast_end_at','2026-06-03T12:00:00Z'),('forecast_end_at','2027-01-01T00:00:00Z')]:
            f=fixture();f['funding'][field]=value
            self.assert_blocked(f,'RF10',UNAVAILABLE)
        f=fixture();f['decision_at']='2026-12-31T12:00:00Z'
        for name in ('liquidation','sizing','returns','funding','order_book','edge','drawdown','portfolio','unlock','regime'):
            f[name].update(event_at='2026-12-31T11:59:30Z',known_at=f['decision_at'])
        for name in ('funding','edge'):
            f[name].update(forecast_start_at=f['decision_at'],forecast_end_at='2027-01-01T12:00:00Z')
        self.assert_blocked(f,'RF10',UNAVAILABLE)

    def test_next_hour_plus_24h_cutover_boundary(self):
        def near_cutover(hour,minute,second):
            f=fixture(); instant=datetime(2026,12,30,hour,minute,second,tzinfo=timezone.utc)
            midnight=instant.replace(hour=0,minute=0,second=0)
            shift=midnight-datetime(2026,6,1,tzinfo=timezone.utc)
            f['decision_at']=instant.isoformat()
            for name in ('liquidation','sizing','returns','funding','order_book','edge','drawdown','portfolio','unlock','regime'):
                f[name].update(event_at=(instant-timedelta(seconds=30)).isoformat(),known_at=instant.isoformat())
            f['returns']['event_at']=midnight.isoformat()
            for series in (f['returns']['candidate'],f['returns']['comparators'][0]['points'],f['returns']['benchmark']):
                for point in series:
                    for field in ('period_end','known_at'):
                        point[field]=(datetime.fromisoformat(point[field])+shift).isoformat()
            for name in ('edge','funding'):
                f[name].update(forecast_start_at=instant.isoformat(),forecast_end_at=(instant+timedelta(hours=24)).isoformat())
            return f
        self.assertEqual(replay(near_cutover(22,59,59))['RF15']['verdict'],PASS)
        self.assert_blocked(near_cutover(23,0,0),'RF15',UNAVAILABLE)

    def test_pending_budget_and_reserves(self):
        for field in ('pending_orders_complete','pending_reserves_complete','pending_orders','pending_reserves'):
            f=fixture();del f['portfolio'][field]
            self.assert_blocked(f,'RF14',UNAVAILABLE)
        f=fixture();pos=deepcopy(f['portfolio']['positions'][0]);del pos['position_id']
        pending=dict(pos,order_id='pending',risk_id='pending',reserved_cash_usdt=5,stressed_loss_usdt=3)
        reserve=dict(pos,reserve_id='reserve',risk_id='reserve',reserved_cash_usdt=2,stressed_loss_usdt=1)
        f['portfolio']['pending_orders']=[pending,deepcopy(pending)]
        f['portfolio']['pending_reserves']=[reserve]
        result=replay(f)
        self.assertEqual(result['RF15']['verdict'],PASS,result)
        self.assertEqual(result['RF14']['unique_pending_orders'],1)
        self.assertEqual(result['RF14']['unique_pending_reserves'],1)
        self.assertEqual(result['RF14']['duplicates_collapsed'],2)
        self.assertAlmostEqual(result['RF14']['remaining_stressed_budget_usdt'],7.8)
        self.assertAlmostEqual(result['RF07']['available_cash_after_pending_reserves_usdt'],993)
        f['portfolio']['pending_orders'][0]['stressed_loss_usdt']=4
        self.assert_blocked(f,'RF14',UNAVAILABLE)
        f['portfolio']['pending_orders']=[pending]
        pending['risk_id']='reserve'
        self.assert_blocked(f,'RF14',UNAVAILABLE)
        pending['risk_id']='pending';pending['stressed_loss_usdt']=15
        self.assert_blocked(f,'RF14',KILL)
        pending['stressed_loss_usdt']=3;pending['reserved_cash_usdt']=999
        self.assert_blocked(f,'RF07',KILL)

    def test_missing_stale_cross_scope_and_gate(self):
        for name in ('unlock','regime','funding','portfolio','drawdown','returns','edge','sizing','liquidation','order_book'):
            f=fixture();del f[name];self.assert_blocked(f,'RF15',UNAVAILABLE)
        for key,value in [('unit','USD'),('source_sha256','x'*64),('account_id','wrong'),('asset_id','wrong'),('instrument_id','wrong')]:
            f=fixture();f['sizing'][key]=value
            self.assert_blocked(f,'RF07',UNAVAILABLE)
        f=fixture();f['regime']['externally_validated']=False
        self.assert_blocked(f,'RF15',UNAVAILABLE)
        f=fixture();f['unlock']['verdict']=WARN
        self.assert_blocked(f,'RF15',WARN)

if __name__=='__main__':unittest.main()
