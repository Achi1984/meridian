import unittest
from unittest.mock import patch

from btc_dca_replay import HOUR, replay
from btc_entry_quartile import confirms, paired


class EntryTest(unittest.TestCase):
    def test_symmetric_boundaries_and_flat(self):
        for close, long, short in [(11,False,True),(11.01,False,False),(12.99,False,False),(13,True,False)]:
            self.assertEqual(confirms((12,14,10,close),1),long)
            self.assertEqual(confirms((12,14,10,close),-1),short)
        for side in (-1,1):
            self.assertFalse(confirms((12,12,12,12),side))

    def test_filter_sees_only_prior_candle_and_can_change_next_opportunity(self):
        bars = {i*HOUR:(100,101,99,100) for i in range(-720, 5)}
        bars[0] = (100,103,99,103)
        bars[HOUR] = (103,105,100,103)
        bars[2*HOUR] = (103,104,97,100)
        def permission(history,t):
            return {'direction':1 if t<3*HOUR else 0}
        def structural(history,t,side):
            return (98,'confirmed') if t in (0,HOUR) else (None,'wait')
        with patch('btc_dca_replay.regime',side_effect=permission), patch('btc_dca_replay.setup',side_effect=structural), patch('btc_dca_replay.trail',return_value=98):
            args=(bars,{0:0},0,4*HOUR)
            control=replay(*args)
            alternative=replay(*args,entry_filter=confirms)
        self.assertEqual([p['entryAt'] for p in control['episodes']],[0])
        self.assertEqual([p['entryAt'] for p in alternative['episodes']],[HOUR])
        report=paired(bars,control,alternative)
        self.assertEqual(report['groups']['additional']['count'],1)
        self.assertEqual(report['groups']['rejected']['count'],1)
        self.assertFalse(report['identicalEntryPaths'])
        self.assertAlmostEqual(report['netDelta'],report['groups']['additional']['totalNet']-report['groups']['rejected']['totalNet'])
