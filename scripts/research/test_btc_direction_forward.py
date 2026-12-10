import copy
import unittest
from unittest.mock import patch

import btc_entry_forward as original
import btc_direction_forward as study
from btc_dca_replay import HOUR


class DirectionalStudy(unittest.TestCase):
    def setUp(self):
        self.source = original.announce(1)
        original.confirm(self.source,'a'*40,2)
        self.state = study.announce(self.source,HOUR+1)
        study.confirm(self.state,self.source,'b'*40,HOUR+2)
        self.bars = {i*HOUR: (100,103,99,100) for i in range(-719,8)}
        self.bars[2*HOUR] = (100,103,99,102)
        self.bars[3*HOUR] = (100,103,97,102)

    def advance(self, limit):
        original.observe(self.source,limit,clock=lambda:limit,
                         candles=lambda a,b:{t:v for t,v in self.bars.items() if a<=t<b},
                         settlements=lambda a,b:{})
        return study.observe(self.state,self.source,'c'*40,limit)

    def test_strict_direction_and_doji(self):
        for side in (-1,1):
            self.assertFalse(study.directional((100,104,96,100),side))
            self.assertTrue(study.directional((100,104,96,100+side),side))
            self.assertFalse(study.directional((100,104,96,100-side),side))

    def test_new_start_and_publication_deadline(self):
        s = study.announce(self.source,HOUR+9)
        self.assertIsNone(s['matchedAccounts'])
        with self.assertRaisesRegex(ValueError,'publication proof'):
            study.observe(s,self.source,'c'*40,2*HOUR)
        shifted = study.confirm(s,self.source,'a'*40,2*HOUR)
        self.assertIsNone(shifted['proof'])
        self.assertEqual(shifted['terms']['start'],3*HOUR)

    def test_candidates_use_previous_hour_and_keep_lifetime_separate(self):
        with patch('btc_dca_replay.regime',return_value={'direction':1}), \
             patch('btc_dca_replay.setup',return_value=(98,'eligible')), \
             patch('btc_dca_replay.trail',return_value=98):
            s = self.advance(4*HOUR)
        first, second = s['candidates']
        self.assertEqual(first['decisions'],dict(original='accepted',quartile='rejected',directional='rejected'))
        self.assertEqual(second['decisions']['directional'],'accepted')
        trade, = s['trades']['directional']
        self.assertEqual((trade['entryAt'],trade['exitAt']),(3*HOUR,3*HOUR))
        account = s['matchedAccounts']['directional']
        self.assertEqual(account['closed'],1)
        self.assertLess(account['realizedNetUSDT'],0)
        self.assertEqual(s['sourceLifetime']['start'],HOUR)
        self.assertEqual(s['terms']['start'],2*HOUR)
        checkpoint=copy.deepcopy(s)
        study.observe(s,self.source,'d'*40,4*HOUR)
        self.assertEqual(s,checkpoint)

    def test_source_receipts_required_and_gap_visible(self):
        self.advance(3*HOUR)
        self.assertEqual(self.state['matchedAccounts']['directional']['equityUSDT'],1000)
        self.source['gaps'].append(dict(first=3*HOUR,through=4*HOUR))
        study.observe(self.state,self.source,'d'*40,4*HOUR)
        self.assertEqual(self.state['pendingHours'],1)
        self.assertEqual(self.state['through'],3*HOUR)
        self.assertEqual(self.state['sourceGaps'],self.source['gaps'])
        self.source['candles'][-1][-1] += 1
        with self.assertRaisesRegex(ValueError,'source batch receipt'):
            study.observe(self.state,self.source,'e'*40,4*HOUR)
        self.source['candles'].pop()
        with self.assertRaisesRegex(ValueError,'incomplete'):
            study.observe(self.state,self.source,'e'*40,4*HOUR)
