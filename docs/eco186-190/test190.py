import unittest,hashlib
from decimal import Decimal as D
from relay import Relay,Stamp
from inputs import rows,read,verify
class Audit(unittest.TestCase):
    def setUp(self):
        self.r=Relay()
        self.t=1797931800000
        self.d='a'*64
    def add(self,i,**kw):
        args=[self.r.trace.stages[i],self.t+100*i,0,('archive','reader','producer','receiver')[i],self.d]
        return self.r.append(120,self.t,self.d,kw.get('key',str(i)),Stamp(*args))
    def test_partial_restart(self):
        self.add(0)
        self.add(1)
        blob=self.r.export()
        self.r=Relay.replay(blob,hashlib.sha256(blob).hexdigest())
        self.assertFalse(self.add(1))
        self.assertIsNone(self.r.trace.lag(120,self.t))
        self.add(2)
        self.add(3)
        self.assertEqual(self.r.trace.lag(120,self.t),(300,300))
        self.assertIsNone(self.r.trace.lag(240,self.t))
    def test_conflict(self):
        self.add(0)
        with self.assertRaises(ValueError):self.add(1,key='0')
        with self.assertRaises(ValueError):self.add(0,key='other')
    def test_stages(self):
        with self.assertRaises(ValueError):self.add(3)
        with self.assertRaises(ValueError):self.r.append(120,self.t,self.d,'1',Stamp('inputs_final',self.t,0,'receiver',self.d))
    def test_restore(self):
        pin=hashlib.sha256(self.r.export()).hexdigest()
        self.add(0)
        with self.assertRaises(ValueError):Relay.replay(self.r.export(),pin)
    def test_revision(self):
        self.add(0)
        with self.assertRaises(ValueError):self.r.append(120,self.t,self.d,'1',Stamp('inputs_received',self.t,0,'reader','b'*64))
    def test_raw(self):
        a,b=rows(),read('verifybars190/result.json')
        self.assertEqual(len(a),len(b))
        for x,y in zip(a,b):
            self.assertEqual((int(x['h']),x['t'],x['tail'],x['lag_ms'],x['settlements']),(y['h'],y['t'],y['hash'],y['prior_log_lag_ms'],y['funding_count']))
    def test_changed_candle(self):
        x=read('raw190/bars1797931800000.json')
        x['data'][0][5]='1'
        with self.assertRaises(ValueError):verify(self.t,x,read('raw190/rates1797931800000.json'),read('raw190/ledger.json')['157544128152']['state'])
    def test_attribution(self):
        r=read('verify190/result.json')
        self.assertEqual(r['union']['count']+r['other']['count'],76)
        self.assertEqual(D(r['all']['net']),D(r['union']['net'])+D(r['other']['net']))
        self.assertLess(abs(sum(D(r[k]['net']) for k in ('maker','ENA_outside_maker','ICP_outside_maker'))-D(r['union']['net'])),D('0.00000002'))
if __name__=='__main__':unittest.main()
