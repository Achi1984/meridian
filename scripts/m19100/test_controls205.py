import unittest
from controls205 import book,reconcile
from history import LOCK


class Controls(unittest.TestCase):
    def test_rounding_and_partial_sale(self):
        # 500 buys seven lots, with three sold first. Full size buys 14.
        args=([(10,30,.1,.2,7.)],[],{10:(20,-.1,.5)},7,False)
        self.assertEqual(book(*args,half=True)[0],[(20,-21.),(30,28.)])
        self.assertEqual(book(*args)[0],[(20,-49.),(30,49.)])

    def test_simultaneous_rotation(self):
        rows,n,c=book([(10,25,.1,.2,6.)],[(10,30,.1,-.1,'ETH')],{},14,True,True)
        self.assertEqual((n,c),(2,0))
        self.assertEqual(rows[0],(25,48.))
        self.assertAlmostEqual(rows[1][1],-25/1.0014)

    def test_loss_resizes(self):
        rows,n,c=book([(10,20,-.5,-.5,6.),(20,30,.1,.1,6.)],[],{},7,False,True)
        self.assertEqual(rows,[(20,-240.),(30,24.)])

    def test_reference(self):
        ref=dict(net='1',dd_pct='0',ex5='',n='1',conflicts='0')
        reconcile(([(10,1)],1,0),ref)
        with self.assertRaises(ValueError):
            reconcile(([(10,2)],1,0),ref)

    def test_guard(self):
        with self.assertRaises(ValueError):
            book([(10,LOCK,.1,.2,4.)],[],{},7,False,True)
