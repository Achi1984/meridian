import unittest
from unittest.mock import patch
import execution as e


def fixture(missing=-1):
    for i in range(40):
        v = not (i == missing or i in (0, 31, 39))
        yield dict(minute=i*e.MIN, valid=str(int(v)), exit_ms=(i+1)*e.MIN+1,
                   algo_net=.01, btc_net=.01)


def check_fixture(rows):
    with patch.multiple(e, START=0, SPLIT=32*e.MIN, END=40*e.MIN):
        return e.replay(rows)


class Tests(unittest.TestCase):
    def test_roundtrip(self):
        for bp in (10,20):
            result=e.simulate([(100,10)],[(99,10)],bp)
            self.assertAlmostEqual(result['net'],(-10-1990*bp/10000)/1000)
            self.assertEqual(result['slippage_bp'],0)
            self.assertAlmostEqual(result['qty'],10)

    def test_depth(self):
        r=e.simulate([(100,4),(120,5)],[(110,1),(90,8)])
        self.assertAlmostEqual(r['qty'],9)
        self.assertAlmostEqual(r['sell_vwap'],830/9)
        self.assertAlmostEqual(r['buy_vwap'],1000/9)
        self.assertAlmostEqual(r['net'],(830-1000-1.83)/1000)
        self.assertGreater(r['slippage_bp'],0)
        self.assertEqual((r['buy_levels'],r['sell_levels']),(2,2))

    def test_thin(self):
        self.assertIsNone(e.simulate([(100,9)],[(99,11)]))
        self.assertIsNone(e.simulate([(100,10)],[(99,9)]))
        self.assertIsNone(e.simulate([],[]))
        for bad in ([(99,10),(98,10)],[(99,0)],[(99,2),(99,2)],[(float('nan'),5)]):
            with self.assertRaises(ValueError):
                e.simulate(bad,[(99,3)])

    def test_kelly(self):
        k=e.Kelly()
        for _ in range(29):
            k.add(1)
        self.assertEqual(k.weight(),0)
        k.add(1)
        self.assertEqual(k.weight(),.125)
        for _ in range(20):
            k.add(-.75)
        self.assertAlmostEqual(k.weight(),.25*(50/80)*.4)
        for _ in range(30):
            k.add(-.75)
        self.assertEqual(k.weight(),0)
        with self.assertRaises(ValueError):
            k.add(float('nan'))

    def test_limits(self):
        b=e.Budget()
        b.tick(0)
        self.assertEqual(b.reserve('ALGO',.2),200)
        self.assertEqual(b.reserve('ALGO',.2),0)
        self.assertAlmostEqual(b.reserve('BTC',.2),50)
        b.settle(1000,dict(ALGO=-.05,BTC=0))
        self.assertEqual(b.reserve('BTC',.2),0)
        b.tick(e.DAY)
        self.assertAlmostEqual(b.reserve('BTC',.25),247.5)
        b.settle(e.DAY+1,dict(BTC=-.4))
        b.tick(e.DAY*2)
        self.assertEqual(b.reserve('BTC',.2),0)
        self.assertTrue(b.frozen)

    def test_holdout(self):
        result=check_fixture(fixture())
        self.assertEqual(result['status'],'offline_diagnostic')
        self.assertEqual(result['counts']['ALGO'],3)
        self.assertEqual(result['counts']['BTC'],3)
        self.assertEqual(result['counts']['duplicate'],4)
        self.assertGreater(result['end_usdt'],1000)

    def test_missing(self):
        self.assertEqual(check_fixture(fixture(33))['status'],'censored_missing_outcome')
        with self.assertRaises(ValueError):
            check_fixture(list(fixture())[:-1])
        with self.assertRaises(ValueError):
            check_fixture(list(fixture())[1:])

    def test_no_early_read(self):
        with patch.object(e.time,'time_ns',return_value=e.END*1000000-1):
            with self.assertRaises(RuntimeError):
                e.run('does-not-exist.csv')

if __name__=='__main__':
    unittest.main()
