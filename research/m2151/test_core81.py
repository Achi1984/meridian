from types import SimpleNamespace
import unittest
import numpy as np
from core81 import replay


class CoreTest(unittest.TestCase):
    def setUp(self):
        self.engine=SimpleNamespace(s=SimpleNamespace(FEES={'base':(.0003,.35),'stress':(.0006,.70)}))

    def test_fixed_fee_and_variable_rate(self):
        def simulate(data,model,cost,lag):
            self.assertEqual((model,lag),('RE134',2))
            rate,fixed=self.engine.s.FEES[cost]
            return (np.array([1000.-500*rate-fixed]),)
        self.engine.simulate=simulate
        for size in (600,1000):
            for mult,cost in enumerate(('base','stress'),1):
                vals,_=replay(self.engine,None,cost,3,size)
                self.assertAlmostEqual(vals[0],size-mult*(.0003*size/2+.35))
                self.assertEqual(self.engine.s.FEES[cost],(.0003*mult,.35*mult))

    def test_restore_when_aborted(self):
        def error(*args):
            raise ArithmeticError()
        self.engine.simulate=error
        with self.assertRaises(ArithmeticError):
            replay(self.engine,None,'stress',2,600)
        self.assertEqual(self.engine.s.FEES['stress'],(.0006,.70))

    def test_unsupported(self):
        for opts in [('base',2,500),('stress',1,600),('other',2,1000)]:
            with self.assertRaises(ValueError):
                replay(self.engine,None,*opts)
