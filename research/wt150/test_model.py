import unittest,hashlib,json,csv
from pathlib import Path
from run150 import first_fill,evidence,delayed
from report150 import select,metrics


class Execution(unittest.TestCase):
    def test_bounds(self):
        for side in (-1,1):
            t=[(999,100,True),(1000,100+side,False),(1001,100,True),
               (1002,100-side,side<0),(899999,100-side,side>0),(900000,100-side,side>0)]
            self.assertEqual(first_fill(side,100,t),899999)
            self.assertEqual(first_fill(side,100,evidence(side,100,t)),899999)
            self.assertIsNone(first_fill(side,100,t[:4]+t[5:]))
            self.assertIsNone(first_fill(side,100,t,0))

    def test_stop_after_fill(self):
        bars=[(100,101,99,100,1),(98,101,97,99,20),(100,103,99,101,2)]
        tape=[(500,97,True),(1000,101,False),(1100,99,True)]
        result,t=delayed(bars,{},set(),1,1,tape)
        self.assertEqual((result[1],t),('tp',1100))
        self.assertEqual(bars[1][0],98)
        result,_=delayed(bars,{},set(),1,1,tape+[(1500,97,True)])
        self.assertEqual(result[1],'sl')

    def test_snapshot(self):
        src=Path('ledger.json').read_bytes()
        self.assertEqual(hashlib.sha256(src).hexdigest(),'c49d77fa6be527b676bb9c0b4325c4c528b87398bbbbcebe1e8154793eba6dcd')
        data=json.loads(src)
        for symbol,arm,n,end in [('SOL','active',234,182.1258),('ALGO','base',22,167.5558),('ALGO','active',72,159.0403)]:
            group=[x for x in data if x['s']==symbol]
            r,_=select(group,[arm])
            m=metrics(r,arm)
            self.assertEqual((m[2],m[4]),(n,end))
        algo=[x for x in data if x['s']=='ALGO']
        self.assertEqual(sum(x['prints'] for x in algo),510660)
        self.assertTrue(all(x['prints'] and (x['zero'] is not None)==(x['base'][1]!='miss') for x in algo))
