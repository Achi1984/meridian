import copy
import unittest
from study import BAR, HOLD, HOUR, inspect_book, shadow

SIGNAL=20808*24*HOUR
AT=SIGNAL+2000
PLACEMENT=AT+1000
EXIT=SIGNAL+HOLD
INST='ONDO-USDT-SWAP'


def book(t,bid=100.,ask=100.01,bid_qty=100.,ask_qty=100.):
    return dict(time=t,T=t,instId=INST,ctVal=1,
                bids=[[bid,bid_qty]],asks=[[ask,ask_qty]])


def trade(t,q,p=100.,sell=True,a=1):
    return dict(T=t,p=p,q=q,m=sell,a=a)


def packet(prints=None):
    original=book(AT)
    e=dict(action='blocked',reason='marketable',coin='ONDO',signal=SIGNAL,
           quote=1e6,day=10e6,relative_volume=2,**inspect_book(original,100.10,.01))
    first=PLACEMENT+100
    return dict(event=e,decision_book=original,signal_close=100.10,
                contract=dict(instId=INST,ctVal=1,tick=.01,lot=1,minimum=1),
                sizing=dict(instId=INST,at=AT,free_usdt=1000,occupied=0,
                            correlation_pass=True),
                placement_book=book(PLACEMENT),
                entry_tape=dict(complete=True,instId=INST,ctVal=1,start_ms=PLACEMENT+1,
                                end_ms=SIGNAL+BAR-1,
                                trades=[trade(first,110)] if prints is None else prints),
                exit_book=book(EXIT,bid=110,ask=110.01,bid_qty=100),
                funding=dict(complete=True,instId=INST,ctVal=1,start_ms=first,
                             end_ms=EXIT,interval_ms=24*HOUR,
                             previous_due_ms=first-HOUR,next_due_ms=first+23*HOUR,
                             settlements=[]))


class StudyTest(unittest.TestCase):
    def test_exact_costs_and_baseline(self):
        r=shadow(packet())
        self.assertEqual(r['status'],'closed_modeled')
        self.assertEqual(r['baseline_net_usdt'],0)
        self.assertEqual(r['modeled_fill_qty'],9)
        self.assertEqual(r['alternative_limit_usdt'],100)
        self.assertAlmostEqual(r['fees_usdt'],900*.0002+990*.0007)
        self.assertAlmostEqual(r['alternative_net_usdt'],90-r['fees_usdt'])
        self.assertAlmostEqual(r['stress_net_usdt'],90-2*r['fees_usdt'])

    def test_other_block_never_repriced(self):
        p=packet(); p['event']['reason']='volume'
        r=shadow(p)
        self.assertEqual(r['status'],'blocked_other')
        self.assertNotIn('alternative_limit_usdt',r)

    def test_original_volume_rechecked(self):
        p=packet(); p['event']['quote']=99999
        self.assertEqual(shadow(p)['reason'],'original volume gate')
        p=packet(); p['event']['day']=9999999
        self.assertEqual(shadow(p)['reason'],'original volume gate')

    def test_archived_event_alone_unknown(self):
        p=packet(); r=shadow(dict(event=p['event']))
        self.assertEqual(r['status'],'unknown')
        self.assertEqual(r['reason'],'contract evidence missing')
        self.assertEqual(r['candidate_bid_usdt'],100)
        self.assertIsNone(r['alternative_net_usdt'])
        self.assertIsNone(r['modeled_fill_qty'])

    def test_missing_risk_and_cash(self):
        for edit in (dict(correlation_pass=False),dict(occupied=5),dict(free_usdt=5)):
            p=packet(); p['sizing'].update(edit)
            self.assertEqual(shadow(p)['status'],'unknown')

    def test_identity_and_receipt_mismatch(self):
        p=packet(); p['decision_book']['instId']='OTHER-USDT-SWAP'
        self.assertEqual(shadow(p)['reason'],'book identity')
        p=packet(); p['decision_book']['bids'][0][1]=200
        self.assertEqual(shadow(p)['reason'],'original audit/book mismatch')

    def test_stale_original_and_placement(self):
        p=packet(); p['decision_book']['T']=AT-30001
        self.assertEqual(shadow(p)['reason'],'book stale')
        p=packet(); p['placement_book']['T']=PLACEMENT-1001
        self.assertEqual(shadow(p)['reason'],'book stale')

    def test_no_chasing_and_no_taker(self):
        p=packet();p['placement_book']=book(PLACEMENT,99.99,100.)
        self.assertEqual(shadow(p)['reason'],'would cross at placement')
        p=packet();p['placement_book']=book(PLACEMENT,100.01,100.02)
        self.assertEqual(shadow(p)['reason'],'queue at candidate price unknown')

    def test_expiry_preserved(self):
        p=packet();p['placement_book']=book(SIGNAL+BAR)
        self.assertEqual(shadow(p)['reason'],'placement time or expiry')

    def test_missing_tape_not_zero(self):
        p=packet();p['entry_tape']['complete']=False
        r=shadow(p)
        self.assertEqual(r['status'],'unknown')
        self.assertIsNone(r['modeled_fill_qty'])
        self.assertIsNone(r['alternative_net_usdt'])

    def test_empty_complete_and_queue_no_fill(self):
        for prints in ([],[trade(PLACEMENT+100,100)],
                       [trade(PLACEMENT+100,1000,sell=False)],
                       [trade(PLACEMENT+100,1000,p=100.01)]):
            r=shadow(packet(prints))
            self.assertEqual(r['status'],'no_fill')
            self.assertEqual(r['alternative_net_usdt'],0)

    def test_below_limit_prints_do_not_erase_queue(self):
        r=shadow(packet([trade(PLACEMENT+100,50,p=99.99)]))
        self.assertEqual(r['status'],'no_fill')

    def test_partial_and_lot_rounding(self):
        p=packet([trade(PLACEMENT+100,104.9)])
        r=shadow(p)
        self.assertEqual(r['status'],'closed_modeled')
        self.assertTrue(r['partial'])
        self.assertEqual(r['modeled_fill_qty'],4)
        self.assertEqual(r['entry_notional_usdt'],400)

    def test_never_use_earlier_or_later_trade(self):
        for t in (PLACEMENT-1,PLACEMENT,SIGNAL+BAR):
            r=shadow(packet([trade(t,110)]))
            self.assertEqual(r['reason'],'trade order or time')

    def test_invalid_tail_not_ignored(self):
        p=packet([trade(PLACEMENT+100,110),trade(PLACEMENT+99,1,a=2)])
        self.assertEqual(shadow(p)['reason'],'trade order or time')

    def test_off_tick_tape_is_unknown_even_after_enough_volume(self):
        for prints in ([trade(PLACEMENT+100,110,p='99.995')],
                       [trade(PLACEMENT+100,110),trade(PLACEMENT+101,1,p='99.995',a=2)]):
            r=shadow(packet(prints))
            self.assertEqual(r['status'],'unknown')
            self.assertEqual(r['reason'],'trade off tick')
            self.assertIsNone(r['alternative_net_usdt'])

    def test_original_bid_cannot_shift_by_one_small_tick(self):
        p=packet()
        p['contract']['tick']='0.00000001'
        p['event'].update(inspect_book(p['decision_book'],100.10,.00000001))
        p['event']['bid']='100.00000001'
        p['placement_book']['bids'][0][0]='100.00000001'
        r=shadow(p)
        self.assertEqual(r['status'],'unknown')
        self.assertEqual(r['reason'],'original exact price mismatch')

    def test_original_ask_limit_and_deepest_must_match_exactly(self):
        for key in ('ask','limit','deepest'):
            p=packet()
            p['contract']['tick']='0.00000001'
            p['event'].update(inspect_book(p['decision_book'],100.10,.00000001))
            from decimal import Decimal
            p['event'][key]=str(Decimal(str(p['event'][key]))+Decimal('.00000001'))
            self.assertEqual(shadow(p)['reason'],'original exact price mismatch')

    def test_missing_exit_is_unvalued(self):
        p=packet();del p['exit_book']
        r=shadow(p)
        self.assertEqual(r['status'],'filled_unvalued')
        self.assertEqual(r['modeled_fill_qty'],9)
        self.assertIsNone(r['alternative_net_usdt'])

    def test_insufficient_exit_depth(self):
        p=packet();p['exit_book']=book(EXIT,110,110.01,5)
        r=shadow(p);self.assertEqual(r['status'],'filled_unvalued')
        self.assertEqual(r['reason'],'exit depth insufficient')
        self.assertIsNone(r['alternative_net_usdt'])

    def test_settlement_at_exit_or_during_receipt(self):
        for delay in (0, 100):
            for rate in (-.001, .001):
                p=packet()
                p['exit_book']['time']=EXIT+delay
                p['funding'].update(interval_ms=8*HOUR,previous_due_ms=SIGNAL,
                    end_ms=EXIT+delay,next_due_ms=EXIT+8*HOUR,settlements=[
                        dict(fundingTime=EXIT,fundingRate=rate,markPrice=105)])
                result=shadow(p)
                self.assertEqual(result['status'], 'filled_unvalued')
                self.assertEqual(result['reason'], 'exit/funding ordering unknown')
                self.assertIsNone(result['alternative_net_usdt'])

    def test_funding_cost_and_double_fee_only(self):
        p=packet(); first=PLACEMENT+100; due=SIGNAL+2*HOUR
        p['funding'].update(interval_ms=8*HOUR,previous_due_ms=due-8*HOUR,
                            next_due_ms=due+8*HOUR,
                            settlements=[dict(fundingTime=due,fundingRate=.001,markPrice=105)])
        r=shadow(p)
        self.assertEqual(r['status'],'closed_modeled')
        self.assertAlmostEqual(r['funding_paid_usdt'],9*105*.001)
        self.assertAlmostEqual(r['alternative_net_usdt'],90-r['fees_usdt']-r['funding_paid_usdt'])
        self.assertAlmostEqual(r['stress_net_usdt'],r['alternative_net_usdt']-r['fees_usdt'])

    def test_funding_gap_and_unexpected_settlement(self):
        p=packet();due=SIGNAL+2*HOUR
        p['funding'].update(interval_ms=8*HOUR,previous_due_ms=due-8*HOUR,
                            next_due_ms=due+8*HOUR,settlements=[])
        self.assertEqual(shadow(p)['reason'],'funding grid incomplete or changed')
        p=packet();p['funding']['settlements']=[dict(fundingTime=due,fundingRate=.001,markPrice=105)]
        self.assertEqual(shadow(p)['reason'],'funding grid incomplete or changed')

    def test_funding_uses_qty_before_settlement(self):
        # An hourly boundary inside the entry window would be impossible for
        # 15m UTC-aligned signals; simultaneous times still remain unknown.
        p=packet();p['funding']['previous_due_ms']=PLACEMENT+100
        self.assertEqual(shadow(p)['reason'],'funding cadence unknown')

    def test_invalid_nan_or_offtick(self):
        for value in (float('nan'),100.005):
            p=packet();p['decision_book']['bids'][0][0]=value
            self.assertEqual(shadow(p)['status'],'unknown')


if __name__=='__main__':
    unittest.main()
