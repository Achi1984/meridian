import tempfile,unittest
from pathlib import Path
from custody import FixtureAuthority,read_local,simulate
from safe import create_pair
class Cases(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.x=Path(tmp.name)/'a'
        self.y=Path(tmp.name)/'b'
        create_pair(self.x,self.y,(1000,900,900,100,{'A':'group'}),['a'])
        self.au=FixtureAuthority()
        self.au.register('test',read_local(self.x,self.y))
    def attempt(self,i=1):
        t=1790000000000+i
        r=dict(token=str(i),account='a',coin='A',event=t,side=1,lots=1,unit=100,loss=5,fee=1)
        event=dict(message=str(i),token=str(i),action='reserve',request=r,ts=t)
        out=simulate(self.x,self.y,'test',self.au,event,{},10)
        self.assertFalse(out['orders'])
        return out['consistent']
    def test_normal(self):
        self.assertTrue(self.attempt())
        self.assertFalse(self.attempt())
        self.assertTrue(self.attempt(2))
    def test_joint_rollback(self):
        old=self.x.read_bytes(),self.y.read_bytes()
        self.assertTrue(self.attempt())
        self.x.write_bytes(old[0])
        self.y.write_bytes(old[1])
        self.assertFalse(self.attempt(2))
        self.assertEqual(self.x.read_bytes(),old[0])
    def test_service_lost(self):
        self.au=None
        self.assertFalse(self.attempt())
    def test_interrupt(self):
        self.au.advance=lambda *args: (_ for _ in ()).throw(OSError())
        self.assertFalse(self.attempt())
        self.assertFalse(self.attempt(2))
    def test_stale(self):
        old=self.au.latest('test')
        self.assertTrue(self.attempt())
        with self.assertRaises(ValueError):self.au.advance('test',old,(1,'stale'))
    def test_reinitialize(self):
        with self.assertRaises(ValueError):self.au.register('test',read_local(self.x,self.y))
if __name__=='__main__':unittest.main()
