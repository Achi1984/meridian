import unittest
from replay import earlier, STEP, simulate, metrics, pd, np, crosses


class Replay(unittest.TestCase):
    def setUp(self):
        self.d = pd.DataFrame(100.,index=pd.date_range('2022-02-01',periods=800,freq=STEP),
                              columns=['open','high','low','close'])

    def test_exact(self):
        for price,rule in [(90,'stop'),(120,'target')]:
            self.d.iloc[1,3] = price
            self.assertEqual(earlier(self.d,0,20,rule,STEP),3)
            self.assertEqual(earlier(self.d,0,20,rule,4*STEP),6)
            self.assertEqual(earlier(self.d,0,2,rule,STEP),2)

    def test_time(self):
        self.assertEqual(earlier(self.d,1,700,'week',STEP),673)
        self.assertEqual(earlier(self.d,1,600,'week',STEP),600)

    def test_loss(self):
        events = [(self.d.index[i],i%4==0,True) for i in [0,2,4,6]]
        _,a,_ = simulate(self.d,events,'EMA',14,15,'pause')
        _,b,_ = simulate(self.d,events,'EMA',14,15,'half')
        self.assertEqual((len(a),len(b)),(1,2))
        self.assertAlmostEqual(a[0][2],2*b[0][2])
        self.assertAlmostEqual(a[0][2],1000*(.9986/1.0014-1))

    def test_prefix(self):
        self.d.iloc[16:32,3] = 110
        self.assertEqual(crosses(self.d.iloc[:32]),[x for x in crosses(self.d) if x[0]<=self.d.index[32]])

    def test_stress(self):
        t = self.d.index[0]
        self.assertEqual(metrics(np.array([900.,950.]),[(t,t,-100),(t,t,50)])[3:],(-100,-50))
