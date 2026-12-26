import unittest
from study180 import targets,ledger,budget


class WeightTest(unittest.TestCase):
    def test_four_states(self):
        for b,v,long in [(0,0,0),(1,0,.25),(0,1,.25),(1,1,.5)]:
            self.assertEqual(targets('dynamic',dict(b=b,v=v)),(1-long,long,0))

    def test_remaining_risk(self):
        held={'algo':('ALGO',400,.04)}
        self.assertAlmostEqual(budget(1000,.5,.04,held,0,True),100)
        self.assertEqual(budget(1000,.5,.04,held,0,False),500)
        self.assertEqual(budget(700,.5,.04,held,0,True),0)

    def test_simultaneous_and_partial(self):
        streams=dict(algo=[(10,100,.1,.1,1,True)],long=[(10,50,.1,.1,'SOL')],
                     sideways=[(10,50,.1,.1,'SOL')])
        f={0:dict(b=True,v=True,sigma={'ALGO':.04,'SOL':.05})}
        trades,j,n,c=ledger(streams,{10:(20,-.1,.5)},14,'combined',f,True)
        self.assertEqual((n,c),(2,1))
        self.assertEqual([x['size'] for x in j if x['symbol']=='ALGO'],[120,130])
        self.assertEqual([x['size'] for x in j if x['symbol']=='SOL'],[100])
        self.assertEqual(sum(p for t,p in trades),11)
