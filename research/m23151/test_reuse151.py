import unittest
import numpy as np
import pandas as pd
from reuse151 import amount,extra,usage,candidates,Q,DAY


class Reuse(unittest.TestCase):
    def test_budget(self):
        self.assertEqual(amount([60,60],14),50)
        self.assertAlmostEqual(amount([49,53],7)*1.0007,49)
        self.assertEqual(amount([0,5],7),0)

    def test_reentry(self):
        track=np.ones((3,289))
        track[0,:]=-.14
        trade=extra(track,1,96,10,50,7,'X',None)
        self.assertAlmostEqual(trade.net,-.07)
        self.assertEqual(trade.exit,10+95*Q)
        track[2,96]=0
        with self.assertRaises(ValueError):
            extra(track,1,96,10,50,7,'X',None)

    def test_sell_before_buy(self):
        self.assertEqual(usage([(Q,2*Q,50),(Q,3*Q,50),(2*Q,3*Q,50)]),(50,100))

    def test_no_reuse_for_same_symbol_or_late_exit(self):
        g=pd.DataFrame(dict(entry=[Q,Q+DAY,Q+2*DAY],symbol=['A','A','B'],
                            win72_step=[288]*3,win72=[1.]*3))
        tracks=np.ones((3,3,289))
        labels=dict.fromkeys(g.entry,'up')
        ex,rows=candidates(g,tracks,7,'test',labels,None)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['age'],48)
        self.assertEqual(ex['new'][Q+2*DAY][1].entry,2*Q+2*DAY)
        g.loc[0,'win72_step']=97
        g.loc[1,'symbol']='C'
        self.assertFalse(candidates(g,tracks,7,'test',labels,None)[1])

    def test_second_trade_limited_by_first_loss(self):
        g=pd.DataFrame(dict(entry=[Q,Q+DAY,Q+2*DAY],symbol=list('ABC'),
                            win72_step=[288]*3,win72=[1.]*3))
        tracks=np.ones((3,3,289))
        tracks[1,0,96]=-9.
        _,rows=candidates(g,tracks,7,'test',dict.fromkeys(g.entry,'up'),None)
        self.assertEqual(rows[0]['size'],50.)
        self.assertAlmostEqual(rows[1]['size']*1.0007,50.5+rows[0]['new'])
