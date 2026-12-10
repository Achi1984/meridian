import copy
import unittest
from unittest.mock import patch

from btc_dca_replay import HOUR, replay
from btc_entry_forward import announce, confirm, observe, RULES, DURATION
from btc_entry_quartile import confirms


class ForwardTest(unittest.TestCase):
    def setUp(self):
        self.report=announce(HOUR//2)
        self.start=self.report['start']
        self.bars={i*HOUR:(100,101,99,100) for i in range(-720,5)}
        self.bars[HOUR]=(100,103,99,103)
        self.bars[2*HOUR]=(103,105,100,103)
        self.bars[3*HOUR]=(103,104,97,100)

    def verify(self):
        confirm(self.report,'1'*40,self.start-10)

    def advance(self,now,fail=False):
        def read(first,end):
            if fail:
                raise ValueError('missing candle')
            return {t:b for t,b in self.bars.items() if first<=t<end}
        return observe(self.report,now,clock=lambda:now,candles=read,settlements=lambda a,b:{})

    def test_requires_remote_proof_before_first_hour(self):
        self.advance(4*HOUR)
        self.assertIsNone(self.report['accounts'])
        self.assertEqual(self.report['through'],self.start)
        replaced=confirm(self.report,'a'*40,self.start)
        self.assertEqual(replaced['start'],2*HOUR)
        self.assertIsNone(replaced['proof'])
        self.assertEqual(replaced['superseded'][0]['start'],self.start)
        self.assertEqual(replaced['end']-replaced['start'],DURATION)
        self.verify()
        with self.assertRaises(ValueError):
            observe(dict(self.report,announcementDigest='bad'),self.start)

    def test_two_books_match_historical_replay_and_retry(self):
        def direction(bars,t):
            return {'direction':1}
        def structural(bars,t,side):
            return (98,'confirmed') if t in (HOUR,2*HOUR) else (None,'wait')
        self.verify()
        with patch('btc_dca_replay.regime',side_effect=direction), patch('btc_dca_replay.setup',side_effect=structural), patch('btc_dca_replay.trail',return_value=98):
            self.advance(2*HOUR,fail=True)
            self.assertEqual(self.report['phase'],'blocked')
            self.assertEqual(self.report['through'],HOUR)
            self.assertIsNone(self.report['accounts'])
            self.advance(3*HOUR)
            self.assertEqual(self.report['coveredHours'],2)
            self.assertEqual(self.report['catchupHours'],1)
            self.assertEqual(self.report['gaps'][0]['recoveredAt'],3*HOUR)
            archived=copy.deepcopy(self.report['candles'])
            self.advance(4*HOUR)
            self.assertEqual(self.report['candles'][:len(archived)],archived)
            self.assertEqual(self.report['coveredHours'],3)
            for name,filter_fn in [('original',None),('quartile',confirms)]:
                ref=replay(self.bars,{},HOUR,4*HOUR,entry_filter=filter_fn)
                self.assertEqual(self.report['accounts'][name]['realizedNetUSDT'],ref['summary']['single']['realized'])
                self.assertEqual(self.report['accounts'][name]['maxDrawdown'],ref['summary']['single']['maxDrawdown'])
            frozen=copy.deepcopy(self.report)
            self.advance(4*HOUR)
            self.assertEqual(self.report,frozen)
            self.assertEqual(self.report['comparison']['additional']['count'],1)
            self.assertEqual(self.report['comparison']['rejected']['count'],1)

    def test_unavailable_announced_settlement_blocks_both(self):
        self.verify()
        self.report['fundingSchedules'].append([HOUR//2,HOUR])
        self.advance(2*HOUR)
        self.assertEqual(self.report['through'],HOUR)
        self.assertIn('announced funding receipt',self.report['gaps'][-1]['error'])
        self.assertIsNone(self.report['accounts'])

    def test_schedule_failure_can_leave_zero_hours_pending(self):
        self.verify()
        d=observe(self.report,self.start,schedule=lambda:[],clock=lambda:self.start)
        self.assertEqual(d['coveredHours'],0)
        self.assertIn('error',d['scheduleError'])
        self.assertEqual(d['initialCashUSDT'],{'original':1000,'quartile':1000})
